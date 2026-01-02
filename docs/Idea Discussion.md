I am thinking if it is possible to make an algorithm or tool to take a list of sentences (extracted from separate articles) and a topic prompt and an NLP or similar (concept relatedness checking model) can pick sentences that are relevant to the topic desired and orders them in a way that makes sense to the topic at hand (but the catch is the model doesn’t output text - it outputs a sequenceID of the selected sentences in the order that makes the best sense for the topic at hand) - so it kind of does a relevance analysis of the sentences from extracted from the separate documents and aggregates a coherent list of sentences that discuss the desired topic prompt 

This is basically like Google’s notebookLM (using reference materials) and generating responses directly from the source materials but - the output is model generated text 
I just want the output to be exact sentences from the source materials (and the source materials to be dynamic) and the algorithm/tool can work with any set of sources (each of which are basically a list of sentences)

Is there a tool that works exactly like this, if not can we build an algorithm to do this - this can include using some open-source models or things like that, do I need to train a new kind of AI model - and what is the research surrounding this specific niche 
What are my options - do a thorough research and show me what my options are with respect to ease of accomplishment and time


---------------------------
Thanks for this detailed idea—it’s a strong foundation for something powerful. To give you the most useful and thorough answer, could you clarify a few points:

1. What is the domain or type of source material you're most interested in? (e.g., academic papers, blog posts, legal texts, general web content?)
2. Are the input sentences already pre-split and cleaned (like preprocessed text), or would the algorithm also need to handle extraction and cleaning?
3. What languages are you targeting, or is this strictly for English?
4. How large is the dataset you expect this to work with? (hundreds of sentences, thousands, or more?)
5. Would you prefer lightweight tools that run locally (easier to prototype and deploy), or are cloud-based and GPU-heavy models okay?

This will help prioritize feasible tools, pretrained models, or potential custom builds.



--------------------------
1. the goal of the app this model is needed for is to actually use subtitles from podcasts, movies, short videos that are discussing multiple things - but we want to extract the portions discussing specific concepts (so it's actually a sequence of sentences - that make up a segment of discussion on a topic) from a source (and a single source can have multiple of these)
2. the input sentences are actually provided as a list of subtitle files (.srt, or this can be converted to Json files with just a list of sentence strings for convenience if required) - since the subtitles are just strings all the algorithm would need to do is analyze the sentiments of the sentences to identify their similarity to / relevance to the topic at hand (in context - i.e. together with the sentences - or subtitle segments that surround them) 
so maybe the first step to this processing should be analysis on the subtitles themselves to identify topics shift points in the transcript and group the subtitle segments that have similar sentiment (sentences that are discussing the same topic become grouped together)
3. For now lets just work with English

4. I am thinking I pick multiple podcasts and movies to source the sequence of segments from (lets go with like 50 subtitles - each with probably hundreds to thousands of sentences - but like we just said now these will be grouped into text chunks that discuss the same topic - so it might be smaller) - but think in-terms of 50 source materials

5. Yes I would prefer lightweight tools but if this is not found I can do GPU-heavy tools also


--------------------------
Got it. I’ll explore existing tools and models that can help you analyze subtitle files to:

* Detect topic segments based on shifts in meaning or sentiment,
* Extract coherent segments that match a given topic prompt,
* Return the sentence IDs in a relevant order without generating new text,
* And work at scale with 50+ files.

I’ll look into existing research, open-source models (like sentence transformers, semantic segmentation models), libraries for topic segmentation and clustering, and evaluate options based on ease of implementation and resource needs.

Hang tight, I’ll update you as soon as it’s ready. You can keep building in the meantime!


--------------------------
Good - I have Read the research and here is what I want
- First lets do Segmentation on Subtitle Transcripts to Generate logical topic-based groupings (basically generating a paragraph level segments with multiple consecutive segments in a group) 

- Then Lets Encode each sentence and chunks (group of sentences gotten from segmentation) and store the high-dimensional sentence embedding vector in VectorDB to store the TopicGroup Embeddings for the Topic Grouped Subtitle (which is basically a subtitle but with longer span - a single topic being discussed) and Also the Individual Segments Embeddings for the source Subtitles 

- Then we use Semantic Search by also generating the Sentence Embeddings of the Query Prompt and doing a Cosine similarity check - the most relevant sentences (or chunks) are those with nearest embeddings to the query. 

- Let’s also use Lexical Search (BM25 Lucene - from elastic search) - keyword overlap ranking enhances the app by functionality like (find all scenes where they say “I love you”). 


(so as result I get a heuristically ordered items of

1. Top groups of sentences by similarity (with their source subtitle transcript ID, start and end segment index) 
2. Top individual sentences by similarity (with their source subtitle transcript ID and index of the segment) 
3. Top keyword based matched sentence by BM25 Lucene search (with their source transcript ID and index of the segment)  
 

Draft the development outline to build these things with high level of detail - what tools I would need and how I should go about building it