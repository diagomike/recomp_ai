import asyncio
from datetime import datetime
from bson import ObjectId
from fastapi import FastAPI, BackgroundTasks, HTTPException
from .database import db, close_db_connection
from .schemas import ProcessingJob, JobStatus, JobType
from .processor import processor

app = FastAPI(title="Recomp AI Backend")

@app.on_event("startup")
async def startup_event():
    # Start the worker in the background
    asyncio.create_task(processor.run_worker())

@app.on_event("shutdown")
async def shutdown_event():
    await close_db_connection()

@app.get("/")
async def root():
    return {"message": "Recomp AI Backend System Ready"}

@app.post("/jobs", response_model=ProcessingJob)
async def create_job(job: ProcessingJob):
    job_dict = job.dict(by_alias=True, exclude_unset=True)
    job_dict["status"] = JobStatus.PENDING
    job_dict["created_at"] = datetime.now()
    job_dict["updated_at"] = datetime.now()
    
    result = await db.jobs.insert_one(job_dict)
    job_dict["_id"] = str(result.inserted_id)
    return job_dict

@app.get("/jobs/{job_id}", response_model=ProcessingJob)
async def get_job(job_id: str):
    job = await db.jobs.find_one({"_id": ObjectId(job_id)})
    if job:
        job["_id"] = str(job["_id"])
        return job
    raise HTTPException(status_code=404, detail="Job not found")
