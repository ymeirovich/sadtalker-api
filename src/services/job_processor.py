"""
Background Job Processor for SadTalker Video Generation.

This module handles the asynchronous processing of video generation jobs,
managing the queue, progress tracking, and integration with the SadTalker service.
"""
import asyncio
import logging
from pathlib import Path
from typing import Dict, Optional, Set
from datetime import datetime, timezone, timedelta

from ..models import (
    ProcessingJob, ProcessingStatus, GeneratedVideo, JobInputFiles,
    AudioMetadata, ImageMetadata, VideoMetadata, ProcessingMetadata,
    ErrorInfo, ValidationErrorCode, ErrorCategory, SystemErrorCode
)
from .sadtalker_service import get_sadtalker_service

logger = logging.getLogger(__name__)


class JobProcessor:
    """
    Asynchronous job processor for video generation tasks.
    
    Manages a queue of processing jobs, handles concurrent processing,
    and provides progress tracking and error handling.
    """
    
    def __init__(self, max_concurrent_jobs: int = 2):
        """Initialize job processor."""
        self.max_concurrent_jobs = max_concurrent_jobs
        self.active_jobs: Dict[str, ProcessingJob] = {}
        self.processing_queue = asyncio.Queue()
        self.running_jobs: Set[str] = set()
        self.sadtalker_service = get_sadtalker_service()
        
        # Start background processing
        self._processing_task = None
        self._stop_event = asyncio.Event()
        
        logger.info(f"🔄 JobProcessor initialized (max_concurrent: {max_concurrent_jobs})")
    
    async def start(self):
        """Start the background job processing task."""
        if self._processing_task is None or self._processing_task.done():
            self._stop_event.clear()
            self._processing_task = asyncio.create_task(self._process_jobs())
            logger.info("▶️ Job processor started")
    
    async def stop(self):
        """Stop the background job processing."""
        if self._processing_task and not self._processing_task.done():
            self._stop_event.set()
            await self._processing_task
            logger.info("⏹️ Job processor stopped")
    
    async def submit_job(self, job: ProcessingJob) -> bool:
        """
        Submit a new job for processing.
        
        Args:
            job: The processing job to submit
            
        Returns:
            True if job was submitted successfully
        """
        try:
            self.active_jobs[job.job_id] = job
            await self.processing_queue.put(job.job_id)
            
            logger.info(f"📥 Job submitted: {job.job_id}")
            logger.info(f"   📊 Queue size: {self.processing_queue.qsize()}")
            logger.info(f"   🏃 Active jobs: {len(self.running_jobs)}")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to submit job {job.job_id}: {e}")
            return False
    
    def get_job_status(self, job_id: str) -> Optional[ProcessingJob]:
        """Get current status of a job."""
        return self.active_jobs.get(job_id)
    
    def get_queue_info(self) -> Dict:
        """Get information about the processing queue."""
        return {
            "queue_size": self.processing_queue.qsize(),
            "active_jobs": len(self.running_jobs),
            "max_concurrent": self.max_concurrent_jobs,
            "total_jobs": len(self.active_jobs)
        }
    
    async def _process_jobs(self):
        """Background task for processing jobs from the queue."""
        logger.info("🔄 Job processing loop started")
        
        try:
            while not self._stop_event.is_set():
                try:
                    # Check if we can process more jobs
                    if len(self.running_jobs) >= self.max_concurrent_jobs:
                        await asyncio.sleep(1.0)  # Wait for capacity
                        continue
                    
                    # Get next job from queue (with timeout to check stop event)
                    try:
                        job_id = await asyncio.wait_for(
                            self.processing_queue.get(), timeout=1.0
                        )
                    except asyncio.TimeoutError:
                        continue  # No job available, check stop event
                    
                    # Validate job still exists
                    if job_id not in self.active_jobs:
                        logger.warning(f"⚠️ Job {job_id} not found in active jobs")
                        continue
                    
                    # Process job in background
                    self.running_jobs.add(job_id)
                    asyncio.create_task(self._process_single_job(job_id))
                    
                except Exception as e:
                    logger.error(f"❌ Error in job processing loop: {e}")
                    await asyncio.sleep(5.0)  # Backoff on errors
                    
        except asyncio.CancelledError:
            logger.info("🛑 Job processing loop cancelled")
            raise
        except Exception as e:
            logger.error(f"❌ Job processing loop crashed: {e}")
    
    async def _process_single_job(self, job_id: str):
        """Process a single job."""
        try:
            job = self.active_jobs[job_id]
            logger.info(f"🎬 Processing job: {job_id}")
            
            # Update job status to started
            job.update_status(ProcessingStatus.PREPROCESSING, "Starting processing")
            job.processing_info.start_processing()
            
            # Progress callback for status updates
            async def progress_callback(status: ProcessingStatus, progress: float):
                job.update_status(status)
                job.processing_info.update_progress(int(progress * 100), status.value)
                logger.debug(f"📈 {job_id}: {status.value} ({progress*100:.1f}%)")
            
            try:
                # Validate input files exist
                audio_path = Path(job.input_files.audio_path)
                image_path = Path(job.input_files.image_path)
                
                if not audio_path.exists():
                    raise FileNotFoundError(f"Audio file not found: {audio_path}")
                if not image_path.exists():
                    raise FileNotFoundError(f"Image file not found: {image_path}")
                
                # Get output path from generation options
                output_path = Path(job.generation_options["output_path"])
                
                # Ensure output directory exists
                output_path.parent.mkdir(parents=True, exist_ok=True)
                
                # Process with SadTalker service
                processing_metadata, video_metadata = await self.sadtalker_service.generate_video(
                    audio_path=audio_path,
                    image_path=image_path,
                    output_path=output_path,
                    fps=job.generation_options.get("output_fps", 25),
                    still_mode=job.generation_options.get("still_mode", True),
                    preprocess=job.generation_options.get("preprocess", "full"),
                    enhancer=job.generation_options.get("enhancer"),
                    progress_callback=progress_callback
                )
                
                # Create successful result
                result = GeneratedVideo.create_from_file(
                    file_path=str(output_path),
                    video_metadata=video_metadata,
                    processing_metadata=processing_metadata,
                    job_id=job_id,
                    retention_days=7
                )
                
                # Mark job as completed
                job.complete_with_result(result)
                
                logger.info(f"✅ Job completed successfully: {job_id}")
                logger.info(f"   📹 Video: {output_path}")
                logger.info(f"   ⏱️ Duration: {job.processing_info.processing_time_seconds:.1f}s")
                
            except FileNotFoundError as e:
                # Input file validation error
                error_info = ErrorInfo(
                    error_code=ValidationErrorCode.MISSING_REQUIRED_FILE.value,
                    error_message=str(e),
                    error_category=ErrorCategory.VALIDATION,
                    occurred_at=datetime.now(timezone.utc),
                    recoverable=True
                )
                
                job.fail_with_error(error_info)
                logger.error(f"❌ Job failed - file not found: {job_id}")
                
            except RuntimeError as e:
                # SadTalker processing error
                error_info = ErrorInfo(
                    error_code=SystemErrorCode.PROCESSING_FAILED.value,
                    error_message=f"Video generation failed: {str(e)}",
                    error_category=ErrorCategory.PROCESSING,
                    occurred_at=datetime.now(timezone.utc),
                    recoverable=True,
                    details={"sadtalker_error": str(e)}
                )
                
                job.fail_with_error(error_info)
                logger.error(f"❌ Job failed - processing error: {job_id}")
                
            except Exception as e:
                # Unexpected system error
                error_info = ErrorInfo(
                    error_code=SystemErrorCode.INTERNAL_SERVER_ERROR.value,
                    error_message=f"Unexpected error during processing: {str(e)}",
                    error_category=ErrorCategory.SYSTEM,
                    occurred_at=datetime.now(timezone.utc),
                    recoverable=False,
                    details={"exception_type": type(e).__name__, "exception_message": str(e)}
                )
                
                job.fail_with_error(error_info)
                logger.error(f"❌ Job failed - system error: {job_id}: {e}")
                
        except Exception as e:
            logger.error(f"❌ Critical error processing job {job_id}: {e}")
            
            # Last resort error handling
            if job_id in self.active_jobs:
                error_info = ErrorInfo(
                    error_code=SystemErrorCode.INTERNAL_SERVER_ERROR.value,
                    error_message="Critical processing error",
                    error_category=ErrorCategory.SYSTEM,
                    occurred_at=datetime.now(timezone.utc),
                    recoverable=False
                )
                self.active_jobs[job_id].fail_with_error(error_info)
        
        finally:
            # Always remove from running jobs
            self.running_jobs.discard(job_id)
    
    async def cleanup_completed_jobs(self, max_age_hours: int = 24):
        """Clean up old completed/failed jobs from memory."""
        cutoff_time = datetime.now(timezone.utc) - timedelta(hours=max_age_hours)
        
        jobs_to_remove = []
        for job_id, job in self.active_jobs.items():
            if (job.status in [ProcessingStatus.COMPLETED, ProcessingStatus.FAILED] and
                job.created_at < cutoff_time):
                jobs_to_remove.append(job_id)
        
        for job_id in jobs_to_remove:
            del self.active_jobs[job_id]
            logger.info(f"🗑️ Cleaned up old job: {job_id}")
        
        if jobs_to_remove:
            logger.info(f"🧹 Cleaned up {len(jobs_to_remove)} old jobs")


# Global job processor instance
_job_processor: Optional[JobProcessor] = None


async def get_job_processor() -> JobProcessor:
    """Get global job processor instance."""
    global _job_processor
    if _job_processor is None:
        _job_processor = JobProcessor()
        await _job_processor.start()
    return _job_processor


async def initialize_job_processor(max_concurrent_jobs: int = 2) -> JobProcessor:
    """Initialize global job processor instance."""
    global _job_processor
    
    # Stop existing processor if running
    if _job_processor is not None:
        await _job_processor.stop()
    
    _job_processor = JobProcessor(max_concurrent_jobs=max_concurrent_jobs)
    await _job_processor.start()
    return _job_processor