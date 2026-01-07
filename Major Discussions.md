# New Data Model
```prisma.schema
// prisma/schema.prisma

generator client {
  provider = "prisma-client-js"
}

datasource db {
  provider = "mongodb"
  url      = env("DATABASE_URL")
}

// -----------------------------------------------------------------------------
// 1. User & Personalization Layer
// -----------------------------------------------------------------------------

model User {
  id            String   @id @default(auto()) @map("_id") @db.ObjectId
  email         String   @unique
  name          String?
  createdAt     DateTime @default(now())

  interestClusters InterestCluster[]
  interactions     UserInteraction[]
  createdSequences Sequence[]        @relation("CreatedBy")
}

type InterestCluster {
  label     String   
  embedding Float[]  
  weight    Float    
}

model UserInteraction {
  id        String   @id @default(auto()) @map("_id") @db.ObjectId
  userId    String   @db.ObjectId
  user      User     @relation(fields: [userId], references: [id])
  
  sequenceId String? @db.ObjectId
  sequence   Sequence? @relation(fields: [sequenceId], references: [id])
  
  type      InteractionType
  duration  Int?            
  timestamp DateTime        @default(now())
}

enum InteractionType {
  VIEW
  LIKE
  COMMENT
  SHARE
  SKIP
  EDIT_COPY
}

// -----------------------------------------------------------------------------
// 2. Raw Data Layer (The Content)
// -----------------------------------------------------------------------------

model SubtitleTrack {
  id          String   @id @default(auto()) @map("_id") @db.ObjectId
  filename    String
  uploadedAt  DateTime @default(now())
  contentHash String   @unique 

  mediaSource MediaSource

  // Status flags to know if we need to call Python
  transcriptionStatus JobStatus @default(PENDING)
  faceTrackingStatus  JobStatus @default(PENDING)

  // EMBEDDED SEGMENTS (WhisperX Output)
  segments    SegmentInstance[]

  // FACE TRACKING DATA (Python Output)
  // We reference a separate model because this data can be huge 
  // and we don't want to load it every time we load the track.
  faceTrackingId String? @db.ObjectId
  faceTracking   FaceTrackingData? @relation(fields: [faceTrackingId], references: [id])

  clips       VirtualClip[]
}

type MediaSource {
  type MediaType 
  url  String?   
  path String?   
}

enum MediaType {
  YOUTUBE
  LOCAL_FILE
  REMOTE_URL
}

enum JobStatus {
  PENDING
  PROCESSING
  COMPLETED
  FAILED
}

// -----------------------------------------------------------------------------
// 3. AI Analysis Data (New)
// -----------------------------------------------------------------------------

model FaceTrackingData {
  id        String   @id @default(auto()) @map("_id") @db.ObjectId
  trackId   String   @unique @db.ObjectId // One-to-one with Track
  
  // Array of detected faces and their movements
  // We identify faces by a unique ID (e.g., "Face_A") to track the same person across frames
  detectedFaces DetectedFace[]
  
  // Raw frame data might be too big for Mongo Document (16MB limit).
  // Strategy: Store sampled keyframes (e.g., 2fps) or store precise bounding boxes 
  // only for active speaking segments.
  timeline      FaceTimelineEvent[] 
}

type DetectedFace {
  faceId    String  // "face_1"
  label     String? // "Tom Cruise" (if identified)
  embedding Float[] // For re-identification across different video files
}

type FaceTimelineEvent {
  timestamp   Int // ms
  // List of faces visible at this specific timestamp
  visibleFaces FaceBoundingBox[]
}

type FaceBoundingBox {
  faceId String
  x      Float // 0.0 to 1.0 (relative coordinates)
  y      Float
  w      Float
  h      Float
}

// -----------------------------------------------------------------------------
// 4. Job Queue & Rendering (New)
// -----------------------------------------------------------------------------

// Tracks long-running Python tasks (Whisper, Face Scan, FFmpeg Render)
model ProcessingJob {
  id        String   @id @default(auto()) @map("_id") @db.ObjectId
  type      JobType
  status    JobStatus @default(PENDING)
  
  // Payloads
  inputDetails  Json? // What file to process?
  outputDetails Json? // Where is the result? (e.g., S3 URL of generated video)
  
  createdAt DateTime @default(now())
  updatedAt DateTime @updatedAt
}

enum JobType {
  TRANSCRIPTION_WHISPER
  FACE_TRACKING
  VIDEO_RENDER_FFMPEG
}

// -----------------------------------------------------------------------------
// 5. Abstraction & Sequencing Layer
// -----------------------------------------------------------------------------

model TextDictionary {
  id        String   @id @default(auto()) @map("_id") @db.ObjectId
  content   String   @unique 
  embedding Float[]
  globalUsageCount Int @default(1)
}

type SegmentInstance {
  uid        String 
  textRefId  String @db.ObjectId 
  startTime  Int 
  endTime    Int 
}

model VirtualClip {
  id         String @id @default(auto()) @map("_id") @db.ObjectId
  label      String?
  trackId    String        @db.ObjectId
  track      SubtitleTrack @relation(fields: [trackId], references: [id])
  rangeStart Int 
  rangeEnd   Int
  embedding  Float[]
  nodes      SequenceNode[]
}

model Sequence {
  id          String   @id @default(auto()) @map("_id") @db.ObjectId
  title       String
  isPublic    Boolean  @default(false)
  
  creatorId   String   @db.ObjectId
  creator     User     @relation("CreatedBy", fields: [creatorId], references: [id])

  forkedFromId String? @db.ObjectId
  forkedFrom   Sequence? @relation("SequenceVersions", fields: [forkedFromId], references: [id], onDelete: NoAction, onUpdate: NoAction)
  versions     Sequence[] @relation("SequenceVersions")

  embedding         Float[]   
  signatureKeywords String[]  

  parentNodes SequenceNode[] @relation("NestedSequence")
  children    SequenceNode[] @relation("SequenceContent")
}

model SequenceNode {
  id          String @id @default(auto()) @map("_id") @db.ObjectId
  sequenceId  String   @db.ObjectId
  sequence    Sequence @relation("SequenceContent", fields: [sequenceId], references: [id])
  type        NodeType
  clipId      String?      @db.ObjectId
  clip        VirtualClip? @relation(fields: [clipId], references: [id])
  nestedSeqId String?    @db.ObjectId
  nestedSeq   Sequence?  @relation("NestedSequence", fields: [nestedSeqId], references: [id])
  rank        String 
}

enum NodeType {
  CLIP
  SEQUENCE
}
```


## Discussions between Daniel Mitiku and Gemini for App Dev Architecture


### Daniel Mitiku: 
"""
I want to create an App where I can upload subtitle scripts in JSON or SRT format - then I can build chapters by collecting segments together in intelligent ways (the most straight forward of which is to group consequent segments discussing the same topic from a podcast or maybe from the same scene of a movie) I should also be able to group chapters into a higher order chapter and so on hierarchically. then I should also be able to sequence chapters from different subtitle files into some sort of multi-source chapter sequence which can be duplicated and edited to create a different version (because it's all just abstract representation of sequence of segments from different subtitle files) - so I want to build this using the latest version of Nextjs 16. I will use the ShadCN library of components for rapid construction of the UI - but I want to nail an optimal, highly decoupled data-structure for the app to function smoothly and efficiently especially when we scale to large volumes of subtitles  - we need to handle duplicate segments, how to make efficient referencing for chapters - (if we copy the text of segments - database will fill; if we just reference always then loading might be slow)

please put on your coding expertise and analyze all these requirements and workout and efficient data model and data-structure for this implementation
"""

### Gemini: 
"""
Hello! As your coding partner, I understand you are looking to build a sophisticated "Subtitle Orchestration" application using **Next.js 16** and **ShadCN**.

This is a fantastic architectural challenge. The core of your request lies in handling **Non-Linear Editing (NLE)** concepts (sequencing, slicing, nesting) applied to text data.

To succeed, we must prioritize a **"Reference-Based, Storage-Light"** architecture. If we copy text every time we create a chapter, the database will bloat rapidly. If we reference inefficiently (e.g., storing arrays of thousands of Segment IDs), queries will choke.

Here is the high-level plan to achieve an optimal, decoupled data structure.

### 1. The Strategy: "Virtual Clips"

Instead of thinking of a "Chapter" as a bucket of text, we will treat it as a **Virtual Clip** (a window of time).

* **Raw Data:** Stored once, immutable.
* **Chapters:** Stored as "pointers" (Source ID + Start Time + End Time).
* **Sequences:** Ordered lists of pointers.

This ensures that even if you have a chapter spanning 1,000 segments, the database only stores **3 values** (Source, Start, End), not 1,000 rows of text.

### 2. The Data Model (Schema)

I will describe this using a relational model (e.g., PostgreSQL which works beautifully with Next.js/Prisma or Drizzle).

#### A. The Ingestion Layer (Immutable)

This layer stores the raw uploaded content.

1. **`SubtitleTrack`**
* Represents a single uploaded file (JSON/SRT).
* **Fields:** `id`, `filename`, `uploadDate`, `contentHash` (to prevent duplicate file uploads).


2. **`Segment`**
* The atomic unit of a subtitle.
* **Fields:**
* `id` (PK)
* `trackId` (FK -> SubtitleTrack)
* `startTime` (Int/Float - milliseconds are best for precision)
* `endTime`
* `text` (The actual content)
* `embedding` (Optional: Vector data for your "intelligent grouping" feature later).


* **Performance Note:** Create a composite index on `[trackId, startTime]`. This makes fetching all text for a specific chapter almost instant, regardless of size.



#### B. The Abstraction Layer (The "Chapters")

This layer creates logical groups without duplicating text.

3. **`VirtualClip`** (This is your "Chapter")
* Represents a specific range within a source file.
* **Fields:**
* `id` (PK)
* `trackId` (FK -> SubtitleTrack)
* `rangeStart` (Time or Segment Index)
* `rangeEnd` (Time or Segment Index)
* `label` (e.g., "Scene 1", "Topic: React Hooks")
* `tags` (Array of strings)





#### C. The Composition Layer (The "Sequences")

This layer handles the hierarchy and multi-source sequencing.

4. **`Sequence`**
* Represents a container (a playlist, a version, or a higher-order chapter).
* **Fields:** `id`, `title`, `version`, `isRoot` (boolean).


5. **`SequenceNode`**
* Represents an item *inside* a Sequence. It effectively implements a **Doubly Linked List** or uses **Lexorank** for easy reordering.
* **Fields:**
* `id` (PK)
* `parentId` (FK -> Sequence)
* `type` (Enum: 'CLIP', 'NESTED_SEQUENCE')
* `referenceId` (FK -> points to either `VirtualClip` ID or another `Sequence` ID)
* `orderRank` (String/Int for sorting)





---

### 3. Implementation Instructions

Here is the Typescript/Prisma schema representation to visualize this structure. You can use this with **Next.js 16**.

#### Step 1: Define the Schema (Prisma Example)

```prisma
// schema.prisma

model SubtitleTrack {
  id          String   @id @default(cuid())
  filename    String
  uploadedAt  DateTime @default(now())
  // Hash of file content to detect duplicates on upload
  contentHash String   @unique 

  segments    Segment[]
  clips       VirtualClip[]
}

model Segment {
  id        String @id @default(cuid())
  trackId   String
  startTime Int    // Milliseconds
  endTime   Int    // Milliseconds
  text      String @db.Text
  
  // Link back to track
  track     SubtitleTrack @relation(fields: [trackId], references: [id])

  // Composite index is CRITICAL for performance
  @@index([trackId, startTime]) 
}

model VirtualClip {
  id         String @id @default(cuid())
  label      String?
  
  // The Reference Strategy
  trackId    String
  track      SubtitleTrack @relation(fields: [trackId], references: [id])
  
  // We define the chapter by TIME range, not by linking ID lists
  rangeStart Int 
  rangeEnd   Int

  // Used in sequences
  nodes      SequenceNode[]
}

model Sequence {
  id          String   @id @default(cuid())
  title       String
  description String?
  updatedAt   DateTime @updatedAt

  // Self-referencing allows infinite hierarchy (Sequence inside Sequence)
  parentNodes SequenceNode[] @relation("NestedSequence")
  
  // The items inside this sequence
  children    SequenceNode[] @relation("SequenceContent")
}

model SequenceNode {
  id          String @id @default(cuid())
  
  // The container this node belongs to
  sequenceId  String
  sequence    Sequence @relation("SequenceContent", fields: [sequenceId], references: [id])

  // Polymorphic-style association (Either a Clip OR a Nested Sequence)
  type        NodeType // Enum: CLIP, SEQUENCE
  
  clipId      String?
  clip        VirtualClip? @relation(fields: [clipId], references: [id])
  
  nestedSeqId String?
  nestedSeq   Sequence?    @relation("NestedSequence", fields: [nestedSeqId], references: [id])

  // Lexorank or float for easy drag-and-drop reordering
  rank        String 
}

enum NodeType {
  CLIP
  SEQUENCE
}

```

#### Step 2: Efficient Data Fetching in Next.js 16

When you need to render a "Chapter" (VirtualClip), you do **not** store the text in the `VirtualClip` table. You fetch it on demand.

In Next.js 16, you can use a Server Action or RSC (React Server Component) to fetch the text only when the user expands that chapter.

```typescript
// actions/getChapterContent.ts
'use server'

import db from '@/lib/db'

export async function getChapterContent(clipId: string) {
  // 1. Get the range definition
  const clip = await db.virtualClip.findUnique({
    where: { id: clipId },
    select: { trackId: true, rangeStart: true, rangeEnd: true }
  });

  if (!clip) throw new Error("Clip not found");

  // 2. Fetch only the segments within that range
  // This is extremely fast due to the composite index
  const segments = await db.segment.findMany({
    where: {
      trackId: clip.trackId,
      startTime: { gte: clip.rangeStart },
      endTime: { lte: clip.rangeEnd }
    },
    orderBy: { startTime: 'asc' }
  });

  return segments;
}

```

### 4. Handling Your Specific Requirements

**1. "Intelligent ways to group segments"**

* Because our data model is "Range-based", you can write a script (using Python or Node) that iterates over the `Segment` table.
* It analyzes the text/embeddings. When it detects a topic shift (e.g., at time 10:05), it simply creates a new row in the `VirtualClip` table: `{ start: 0, end: 10:05 }`.
* You don't need to move text around, just create lightweight pointers.

**2. "Duplicate segments... database will fill"**

* **Solution:** We store text ONLY in the `Segment` table.
* If you create 50 different versions/edits of a movie scene, you are only creating 50 lightweight `SequenceNode` rows (approx. a few KB of data), while the heavy text remains stored once.

**3. "Hierarchy... multi-source chapter sequence"**

* The `SequenceNode` table handles this.
* A `Sequence` can contain a `SequenceNode` that points to a `VirtualClip` (from Movie A) and the next node points to a `VirtualClip` (from Podcast B).
* Since `SequenceNode` can also point to another `Sequence`, you get infinite nesting (Chapter -> Act -> Movie -> Saga).

**4. "Versioning"**

* To create a "Different Version", you simply query the `Sequence` and its `SequenceNodes`, then create a **Deep Copy** of just the structure (new IDs for Sequence and Nodes) pointing to the *same* `VirtualClips`. This is instant and cheap.

### Next Steps

This structure provides the decoupling you need. The UI (ShadCN) will iterate over `SequenceNodes` and render them as list items.

**Would you like me to generate the Code for the "Ingestion Service" that parses an SRT file and populates the `Segment` table efficiently?**

"""


### Daniel Mitiku:
"""
can we make uniqueness not at the SubtitleTrack but at the Segment level so that when we have hundreds of thousands of subtitles most of their segments will have the same text -(i.e. at segment level most sentences are same - even within a single subtitle the people can say the same thing 50 times) so let's make the text of segments unique and the multiple places where the sentence is re-used can use this unique segment
"""

### Gemini:
"""
 That is a brilliant optimization strategy! You are essentially describing the **Flyweight Design Pattern** applied to database storage.

By decoupling the "Content" (what is said) from the "Occurrence" (when and where it is said), we transform your database into a highly efficient dictionary. This is exactly how compression algorithms work.

### The "Dictionary" Architecture

Here is the revised architectural approach:

1. **`TextDictionary`**: A repository of every unique sentence ever spoken in your library. If 50 files have the sentence "I love coding", we store that string **once**.
2. **`SegmentInstance`**: A lightweight record that says: "At time `10:00` in `Movie A`, text `#4592` was displayed."

### Updated Data Model (Prisma Schema)

We will introduce a `TextDictionary` model and modify the `Segment` model to reference it.

```prisma
// schema.prisma

model SubtitleTrack {
  id          String   @id @default(cuid())
  filename    String
  // ... metadata
  
  segments    SegmentInstance[]
  clips       VirtualClip[]
}

// 1. The Unique Content Store (The "Dictionary")
model TextDictionary {
  id        Int      @id @default(autoincrement())
  
  // The actual text content. 
  // We add a unique constraint so the DB enforces deduplication.
  content   String   @unique 
  
  // Optional: A hash (SHA256) of the content. 
  // Useful for faster lookups if content strings are very long.
  contentHash String? @unique 

  // Inverse relation to see everywhere this sentence is used
  occurrences SegmentInstance[]
}

// 2. The Occurrence (Lightweight Pointer)
model SegmentInstance {
  id             String        @id @default(cuid())
  
  trackId        String
  track          SubtitleTrack @relation(fields: [trackId], references: [id])

  // Instead of storing string, we store an Integer ID (4 bytes)
  textId         Int
  textMetadata   TextDictionary @relation(fields: [textId], references: [id])

  startTime      Int
  endTime        Int
  
  // Composite Index remains crucial for fetching chapters quickly
  @@index([trackId, startTime])
}

// VirtualClip, Sequence, SequenceNode remain largely the same, 
// but they now indirectly reference text via SegmentInstance -> TextDictionary

```

---

### The Challenge: High-Performance Ingestion

The trade-off for this massive storage saving is **Write Complexity**. When you upload an SRT file with 1,000 lines, you can't just "dump" them. You have to:

1. Check which lines already exist in the `TextDictionary`.
2. Create the ones that don't.
3. Get the IDs for *all* of them (new and old).
4. Link them to the timecodes.

If you do this one by one (loop -> check -> insert), it will be painfully slow. We need a **Bulk Upsert Strategy**.

### Implementation: The Optimized Ingestion Script

Here is how we handle the "Ingestion" using Next.js 16 and Prisma efficiently. We will use a `Map` to handle the deduplication in memory before hitting the DB.

```typescript
// services/ingestSubtitle.ts
import db from '@/lib/db' // Your Prisma client instance
import { parse } from 'srt-parser-2' // A popular SRT parsing library

export async function ingestSubtitle(fileContent: string, filename: string) {
  const parser = new parse()
  const srtEntries = parser.fromSrt(fileContent)

  // 1. Create the Track Record
  const track = await db.subtitleTrack.create({
    data: { filename }
  })

  // 2. Extract Unique Texts from THIS file
  // We use a Set to deduplicate within the file immediately
  const uniqueTextsInFile = new Set<string>()
  srtEntries.forEach(entry => uniqueTextsInFile.add(entry.text))

  // 3. Sync with DB Dictionary (The "Upsert" Logic)
  // We find which texts already exist in DB to get their IDs
  const existingDictItems = await db.textDictionary.findMany({
    where: {
      content: { in: Array.from(uniqueTextsInFile) }
    }
  })

  // Create a Map: "Content String" -> ID
  const textIdMap = new Map<string, number>()
  existingDictItems.forEach(item => textIdMap.set(item.content, item.id))

  // Identify which texts are strictly NEW
  const newTextsToCreate = Array.from(uniqueTextsInFile)
    .filter(text => !textIdMap.has(text))

  // Bulk Insert only the NEW texts
  if (newTextsToCreate.length > 0) {
    // Note: createMany is supported in most Prisma adapters (Postgres/MySQL)
    await db.textDictionary.createMany({
      data: newTextsToCreate.map(text => ({ content: text })),
      skipDuplicates: true // Safety net
    })

    // Re-fetch the newly created items to get their IDs
    const newItemsRefetched = await db.textDictionary.findMany({
      where: {
        content: { in: newTextsToCreate }
      }
    })
    
    newItemsRefetched.forEach(item => textIdMap.set(item.content, item.id))
  }

  // 4. Create Segment Instances (Bulk)
  // Now we map the original timecodes to the Text IDs
  const segmentsData = srtEntries.map(entry => {
    const textId = textIdMap.get(entry.text)
    
    if (!textId) {
      console.error(`Missing ID for text: ${entry.text}`)
      return null
    }

    return {
      trackId: track.id,
      textId: textId,
      startTime: parseSrtTime(entry.startTime), // Helper to convert "00:00:01,000" to ms
      endTime: parseSrtTime(entry.endTime)
    }
  }).filter(Boolean) // Remove any nulls

  // Final Bulk Insert of Segments
  await db.segmentInstance.createMany({
    data: segmentsData as any
  })

  return { success: true, trackId: track.id, segmentsCount: segmentsData.length }
}

// Helper: Convert SRT time string to Milliseconds Integer
function parseSrtTime(timeString: string): number {
  const [h, m, s, ms] = timeString.split(/[:,]/).map(Number)
  return (h * 3600000) + (m * 60000) + (s * 1000) + ms
}

```

### Why this is robust for scale

1. **Network Traffic:** When you query a chapter, you are JOINing. The DB handles this efficiently.
2. **Versioning:** If you edit the text of a segment for a specific version (e.g., fixing a typo), you simply create a *new* entry in `TextDictionary` and point that specific `SegmentInstance` to the new ID. The other 99 instances of that sentence remain untouched.
3. **Search:** You can search `TextDictionary` once for "Concept", get the ID, and then instantly find every timestamp in every movie where that concept appears via the `textId` index.

Would you like to move on to the **Frontend Data Fetching** strategy to ensure these joined tables load instantly in your ShadCN UI?
"""


### Daniel Mitiku:
"""
let's make sure to also include embedding vectors at segments (done on the unique texts) and also do a computation of virtual clip level or sequence level embeddings - so that we are able to do semantic search across segments and sequences and enable auto topic shift detection for enhancing the virtual clip creation process.
"""


### Gemini:
"""
Here is the updated architecture. We are integrating **pgvector** (PostgreSQL's vector search extension) directly into the schema.

This approach gives you three layers of semantic power:

1. **Atomic Level (`TextDictionary`)**: Semantic search for specific phrases (e.g., finding all variations of "The economy is crashing").
2. **Clip Level (`VirtualClip`)**: Aggregated embeddings to find "scenes about breakup" or "segments regarding interest rates."
3. **Auto-Segmentation**: Using the atomic embeddings to calculate "semantic velocity" to automatically detect where a conversation topic shifts.

### File 1: The Database Schema

This schema uses the `vector` extension. Note the `extensions` block in the datasource.

### File 2: The Logic Core (Ingestion & AI Analysis)

This service handles the intelligent processing. It includes the `detectTopicShifts` algorithm which uses the embeddings to suggest logical chapter breaks.

### Key Architectural Highlights

1. **Deduplicated Vector Storage**:
* We store the vector on `TextDictionary`. If the phrase "Hello world" appears 50,000 times in your DB, you only pay for the embedding **once**.
* This makes ingestion slightly slower (due to checks) but makes the database massive scalable and cheap to run.


2. **Semantic Velocity (Topic Detection)**:
* The `autoGenerateChapters` function implements a "Semantic Velocity" algorithm.
* It maintains a running "Topic Vector". As it scans segments, it compares the new sentence to the current running topic.
* If the similarity stays high (e.g., > 0.75), it means the conversation is flowing on the same subject.
* If it suddenly drops (e.g., < 0.75), it implies the topic has changed, triggering a "Cut" for a new Virtual Clip.


3. **Virtual Clip Embeddings**:
* When you finalize a chapter (either manually or via the auto-tool), you can calculate the centroid (average) of all text vectors in that range and store it in the `VirtualClip` table.
* This allows you to search your *Chapters* specifically: *"Show me all chapters about 'Climate Change' across all podcasts"* without getting thousands of tiny 3-second segments in the results.



### Next Steps for Implementation

1. **Database:** Ensure your Postgres instance has `pgvector` installed (`CREATE EXTENSION vector;`).
2. **AI Provider:** You will need an API key (OpenAI or similar) to pass into the `ingestAndVectorize` function.
3. **UI:** Use ShadCN's **Slider** component to let the user adjust the `THRESHOLD` sensitivity for the auto-chaptering, visualizing the split points in real-time.
"""


### Daniel Mitiku:
"""
I actually want to use MongoDB for database (if there is anything you can optimize knowing the type of database please do so)

also, I have user data for people who will be using the web application to manipulate subtitle segments - so we need user data management and their preferences - with respect to what type of content they consume (ex. they can like, comment on, create versions from, and how many repetition they watched a sequence for)

because every transcript is going to be associated with a media file that the web application is going to be able to play, we can save a reference to the location in the local pc or URL (for example if the media is a YouTube video or the like)

and the web app is going to play the subtitle segments from different sources as defined by their ordering in the Sequence Item

and I would like a vector embedding for the persons preferences to be saved as some sort of cluster of embeddings for each of the types of content that the person is interested in (ex. an embedding for sports and the type of sports the person likes and also the person might like horror type clips content)

and this will all culminate in the recommendation engine - which actually relates sequences with respect to their closeness in the embedding space (the semantic relation of their words), their lexical closeness (these should be measured by key words commonality - in reverse order) that means let's get all the words and the count for their usage in our dictionary table which contains all unique sentences - and we sort them by count in reverse order - so words that are not used often show up first - and if sequences have these low usage words in common they are probably related), and obviously using the same sequences - or sequences that are versions or each other recommend each other. 

please try to plan for (architecturally) or if possible, adjust the backend architecture according to the above requirements
"""


### Gemini:
"""
This is a significant architectural pivot, but switching to MongoDB actually unlocks some powerful patterns for your specific "NLE" (Non-Linear Editing) and "Recommendation" requirements. MongoDB's flexible document model allows us to keep related data together (like segments in a track) while referencing shared data (like the unique text dictionary).

Here is the analysis of the changes and the optimized architecture:

### 1. MongoDB Optimization: "Embedded Buckets" vs. References

In PostgreSQL, we had a separate `SegmentInstance` table. In MongoDB, that is inefficient.

* **Optimization:** We will **embed** the segments directly inside the `SubtitleTrack` document.
* **Why?** A MongoDB document has a 16MB limit. A compressed segment reference (Start, End, TextID) is ~30 bytes. You can store ~500,000 segments in one document (approx. 500 hours of video). This makes loading a track for playback instant (1 read operation) compared to joining thousands of SQL rows.

### 2. The Recommendation Engine Architecture

Your requirement for "Lexical Closeness" (Reverse Frequency) and "Semantic Closeness" (Vectors) dictates a specific data enrichment strategy:

* **The "Rare Word" Index (TF-IDF Lite):**
* The `TextDictionary` will track a `globalUsageCount`.
* Common words ("the", "is") get high counts. Rare words ("serendipity", "quantum") get low counts.
* **Optimization:** When you create a `Sequence`, we calculate its "Signature Keywords" (the top 5 rarest words in that sequence) and save them on the `Sequence` document.
* **Benefit:** Finding related sequences becomes a fast exact-match query: `find({ signatureKeywords: { $in: currentSequence.keywords } })`.


* **User Interest Clusters (Multi-Centroid):**
* We will not store one single "User Vector". If a user likes *Horror* and *Romance*, averaging them creates a vector for "Stalking" (which is wrong).
* **Optimization:** We store an array of `InterestClusters`. When a user interacts with content, we determine which cluster it's closest to and update *that specific* cluster's centroid.



### 3. The Implementation (Prisma for MongoDB)

Here is the complete, optimized Schema. Note that for MongoDB, we use `Float[]` for vectors in Prisma, as the vector indexing is handled on the MongoDB Atlas side.

### Key Logic Updates

1. **Media Playback**: The `SubtitleTrack` now includes `MediaSource`. When your React frontend plays a sequence, it iterates through the nodes. For a node pointing to `Track A`, it looks at `Track A.mediaSource`. If it is `YOUTUBE`, it mounts a YouTube Player at the specific `startTime`. If it is `LOCAL`, it attempts to load the file path (or asks the user to re-link local file).
2. **User Preferences (The Cluster Approach)**:
* When a user watches a sequence about "Basketball", we don't just overwrite their profile. We look at their `interestClusters`.
* If they have a "Sports" cluster, we nudge that vector closer to the basketball clip.
* If they don't, we create a new cluster.
* This enables the recommendation engine to say: *"Because you like [Sports], here is a Football clip"* AND *"Because you like [Horror], here is a Scary Movie clip"* without confusing the two.


3. **Lexical "Reverse" Search**:
* In the `TextDictionary`, `globalUsageCount` is key.
* Algorithm: `Rarity = 1 / log(globalUsageCount)`.
* When creating a sequence, we scan all words. We pick the top 10 with the highest Rarity score. These are saved as `signatureKeywords`.
* If two sequences both share the keyword "Subprime", they are likely related (Finance), even if their embeddings are slightly different due to tone.



### How to use with Next.js 16

You will interact with this mainly via **Server Actions**.

**Example: Playing a Sequence (Data Fetching)**
Because `segments` are embedded, you need a smart fetcher.

1. Fetch `Sequence` -> Get `SequenceNodes`.
2. For each Node -> Get `VirtualClip`.
3. For each Clip -> Get `SubtitleTrack` (Project only the `mediaSource` and the `segments` needed).
* *Note:* You don't need to fetch the *entire* segments array from the track if MongoDB Atlas Search is used, but typically with Prisma `findUnique`, you get the doc. You can use Prisma `select` to only retrieve `mediaSource` and `id`, and then a separate targeted query if you only want specific segments, OR just load the track's segments into client memory (since text is small references). Given the `TextRefId`, you then fetch the actual string from `TextDictionary` using `findMany({ where: { id: { in: ids } } })`.



This structure is highly scalable for your use case.
"""


### Daniel Mitiku:
"""
I also want to incorporate a FastAPI backend to run whisper model (whisxperX from mbain -github) implementation to generate subtitles from media files, and also I want to implement a method to get a face tracking model to scan source media (if the media file is a video) and return a tracking of the faces and how they move across the video's timeline [ these can be either saved on initial media file upload if subtitle is not given or run on demand when we want to generate videos from sequences we concatenated from across different media files by cuts using their subtitles ] and of-course the FFMPEG instruction Runnings that does the video crop from the sources and generate the output media. I think it is better to handle this with a separate python backend 

what do you think?
"""


### Gemini:
"""
Yes, separating the heavy media processing into a **Python/FastAPI** microservice is absolutely the correct architectural decision.

Node.js (Next.js) is single-threaded and optimized for I/O (handling requests, database queries), while Python is the standard for AI/ML (WhisperX, PyTorch) and has the best wrappers for FFmpeg. Blocking the Node.js event loop with video processing would kill your application's responsiveness.

Here is the updated **Data Model** to support this dual-backend architecture, specifically adding support for **Async Jobs**, **Face Tracking**, and **Render Outputs**.

### Updated Schema: Async Jobs & Face Tracking

I have added a `ProcessingJob` model to track the state of your Python tasks (since they take time) and a structure to store the Face Tracking data.

### The Python Integration Workflow

Here is how your systems will talk to each other to handle **WhisperX** and **Face Tracking**:

#### 1. The Queue System (Middleware)

Do not call the FastAPI endpoints directly and wait. Transcription can take minutes.

* **Next.js** creates a `ProcessingJob` in MongoDB (Status: PENDING).
* **FastAPI** (running a background scheduler like Celery or simple `asyncio` loop) polls this collection OR you use a lightweight queue like **Redis (BullMQ)**.
* **FastAPI** picks up the job, processes it, and writes the result back.

#### 2. Workflow: Auto-Subtitle (WhisperX)

1. **User** uploads a video file via Next.js.
2. **Next.js** saves file to shared storage (e.g., `/mnt/data/uploads` or S3).
3. **Next.js** creates `ProcessingJob` (Type: `TRANSCRIPTION_WHISPER`, Input: `file_path`).
4. **FastAPI** detects the job, runs `whisperx`.
* *Why WhisperX?* It includes forced alignment (word-level timestamps), which is **critical** for your app. Standard Whisper only gives sentence-level, which makes precise "cutting" of video difficult.


5. **FastAPI** outputs a JSON. It calls a Next.js Webhook `POST /api/internal/ingest-result` OR writes to MongoDB directly if you share the DB access.
* *Recommendation:* Call the Next.js API. Keep your complex "TextDictionary" deduplication logic in one place (the Next.js/Typescript side).



#### 3. Workflow: Smart Video Generation (Face Tracking)

This is the "killer feature". When you concatenate segments from different sources to make a vertical video (shorts/reels):

1. **Next.js** sends a `VIDEO_RENDER_FFMPEG` job.
* Input: `Sequence` JSON (List of: FilePath, StartTime, EndTime).


2. **FastAPI** looks at the `FaceTrackingData` for those timestamps.
3. **FFmpeg Logic**:
* If `Face_A` is speaking (active in audio + lips moving), calculating the "Center of Interest".
* Instead of a static center crop, the Python script generates a dynamic `crop=w:h:x:y` filter for FFmpeg that follows the face.


4. **Result**: A generated video that feels professionally edited.
"""