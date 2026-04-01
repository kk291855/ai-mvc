import asyncio
import logging
import time
import traceback
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel

from api.websocket import manager
from models.task import Task, TaskStatus
from services.ai_generator import generate_tests
from services.crawler import crawl_page
from services.executor import execute_tests
from store.memory_store import store

router = APIRouter()


class CreateTaskRequest(BaseModel):
    url: str
    options: Optional[dict] = None


class ExecuteRequest(BaseModel):
    test_ids: Optional[List[str]] = None


async def _ws_send(task_id: str, message: dict):
    await manager.send(task_id, message)


async def run_pipeline(task_id: str, url: str):
    pipeline_start = time.time()

    async def push(msg: dict):
        await _ws_send(task_id, msg)

    try:
        # Step 1: Crawl
        await store.update(task_id, status=TaskStatus.CRAWLING)
        await push({"type": "status", "status": "crawling", "progress_pct": 10,
                    "message": "正在爬取页面结构..."})

        page_analysis = await crawl_page(url)
        await store.update(task_id, page_analysis=page_analysis)
        await push({"type": "status", "status": "crawling", "progress_pct": 30,
                    "message": f"页面爬取完成，发现 {len(page_analysis.forms)} 个表单，{len(page_analysis.buttons)} 个按钮"})
        await push({"type": "log", "level": "info",
                    "text": f"页面标题: {page_analysis.title}"})
        await push({"type": "log", "level": "info",
                    "text": f"发现 {len(page_analysis.forms)} 个表单，{len(page_analysis.buttons)} 个独立按钮，{len(page_analysis.links)} 个导航链接"})

        # Step 2: Generate
        await store.update(task_id, status=TaskStatus.GENERATING)
        await push({"type": "status", "status": "generating", "progress_pct": 40,
                    "message": "AI 正在生成测试用例..."})

        test_cases = await generate_tests(page_analysis)
        await store.update(task_id, test_cases=test_cases)
        await push({"type": "status", "status": "generating", "progress_pct": 60,
                    "message": f"已生成 {len(test_cases)} 个测试用例"})
        await push({"type": "log", "level": "info",
                    "text": f"AI 生成了 {len(test_cases)} 个测试用例"})

        # Step 3: Execute
        await store.update(task_id, status=TaskStatus.EXECUTING)
        await push({"type": "status", "status": "executing", "progress_pct": 65,
                    "message": f"开始执行 {len(test_cases)} 个测试..."})

        test_results = await execute_tests(test_cases, task_id, push)
        await store.update(task_id, test_results=test_results)

        # Completed
        passed = sum(1 for r in test_results if r.status == "passed")
        failed = len(test_results) - passed
        total_ms = int((time.time() - pipeline_start) * 1000)
        await store.update(task_id, status=TaskStatus.COMPLETED, total_duration_ms=total_ms)

        await push({
            "type": "completed",
            "summary": {"passed": passed, "failed": failed, "total": len(test_results)},
        })
        await push({"type": "status", "status": "completed", "progress_pct": 100,
                    "message": f"完成！通过 {passed}/{len(test_results)} 个测试"})

    except Exception as e:
        err_msg = traceback.format_exc()
        logger.error("Pipeline failed:\n%s", err_msg)
        await store.update(task_id, status=TaskStatus.FAILED, error=err_msg)
        await push({"type": "error", "message": f"流水线出错: {e}"})
        await push({"type": "status", "status": "failed", "progress_pct": 0, "message": f"失败: {e}"})


@router.post("/tasks", status_code=202)
async def create_task(body: CreateTaskRequest, background_tasks: BackgroundTasks):
    task_id = str(uuid.uuid4())
    task = Task(
        task_id=task_id,
        url=body.url,
        status=TaskStatus.PENDING,
        created_at=datetime.now(timezone.utc),
    )
    await store.create(task)
    background_tasks.add_task(run_pipeline, task_id, body.url)
    return {
        "task_id": task_id,
        "status": "pending",
        "ws_url": f"ws://localhost:8000/ws/{task_id}",
        "created_at": task.created_at.isoformat(),
    }


@router.get("/tasks/{task_id}")
async def get_task(task_id: str):
    task = await store.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    # Exclude screenshot_base64 to keep the response small
    data = task.model_dump()
    if data.get("page_analysis"):
        data["page_analysis"].pop("screenshot_base64", None)
    return data


@router.get("/tasks/{task_id}/testcases")
async def get_testcases(task_id: str):
    task = await store.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task.test_cases


@router.post("/tasks/{task_id}/execute")
async def execute_task(task_id: str, body: ExecuteRequest, background_tasks: BackgroundTasks):
    task = await store.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    if not task.test_cases:
        raise HTTPException(status_code=400, detail="No test cases available")

    test_cases = task.test_cases
    if body.test_ids:
        test_cases = [tc for tc in test_cases if tc.test_id in body.test_ids]

    async def _exec():
        # 清除旧消息缓冲，确保 ResultPage 只收到本次执行的消息
        manager.clear_buffer(task_id)
        await store.update(task_id, status=TaskStatus.EXECUTING, test_results=[])

        async def push(msg):
            await _ws_send(task_id, msg)

        await push({"type": "status", "status": "executing", "progress_pct": 5,
                    "message": f"开始执行 {len(test_cases)} 个测试用例..."})

        try:
            results = await execute_tests(test_cases, task_id, push)
            passed = sum(1 for r in results if r.status == "passed")
            failed = len(results) - passed
            await store.update(task_id, test_results=results, status=TaskStatus.COMPLETED)
            await push({
                "type": "completed",
                "summary": {"passed": passed, "failed": failed, "total": len(results)},
            })
            await push({"type": "status", "status": "completed", "progress_pct": 100,
                        "message": f"完成！通过 {passed}/{len(results)} 个测试"})
        except Exception as e:
            err = traceback.format_exc()
            logger.error("执行任务失败 task_id=%s:\n%s", task_id, err)
            await store.update(task_id, status=TaskStatus.FAILED, error=err)
            await push({"type": "error", "message": f"执行出错: {e}"})
            await push({"type": "status", "status": "failed", "progress_pct": 0,
                        "message": f"失败: {e}"})

    background_tasks.add_task(_exec)
    return {"message": "Execution started", "task_id": task_id}


@router.get("/tasks/{task_id}/results")
async def get_results(task_id: str):
    task = await store.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task.test_results
