import asyncio
from typing import Dict, List, Optional
from models.task import Task


class MemoryStore:
    def __init__(self, max_tasks: int = 100):
        self._tasks: Dict[str, Task] = {}
        self._lock = asyncio.Lock()
        self.max_tasks = max_tasks

    async def create(self, task: Task) -> None:
        async with self._lock:
            if len(self._tasks) >= self.max_tasks:
                oldest = min(self._tasks.values(), key=lambda t: t.created_at)
                del self._tasks[oldest.task_id]
            self._tasks[task.task_id] = task

    async def get(self, task_id: str) -> Optional[Task]:
        async with self._lock:
            return self._tasks.get(task_id)

    async def update(self, task_id: str, **kwargs) -> None:
        async with self._lock:
            if task_id in self._tasks:
                task = self._tasks[task_id]
                for k, v in kwargs.items():
                    setattr(task, k, v)

    async def list_all(self) -> List[Task]:
        async with self._lock:
            return list(self._tasks.values())


store = MemoryStore()
