"""SSE 事件管理器 - 管理查询流水线的进度推送。"""

import asyncio
from asyncio import Queue


class SSEManager:
    """管理单个查询的 SSE 事件流。"""

    def __init__(self):
        self._queues: dict[str, Queue] = {}

    def create_stream(self, query_id: str) -> Queue:
        """为查询创建 SSE 事件队列。"""
        queue: Queue = Queue()
        self._queues[query_id] = queue
        return queue

    def remove_stream(self, query_id: str) -> None:
        """清理查询的事件队列。"""
        self._queues.pop(query_id, None)

    async def send_progress(self, query_id: str, step: str, label: str, detail: str = "") -> None:
        """推送进度事件。"""
        queue = self._queues.get(query_id)
        if queue:
            await queue.put({
                "event": "progress",
                "data": {"step": step, "label": label, "detail": detail},
            })

    async def send_result(self, query_id: str, result: dict) -> None:
        """推送结果事件。"""
        queue = self._queues.get(query_id)
        if queue:
            await queue.put({"event": "result", "data": result})

    async def send_error(self, query_id: str, message: str) -> None:
        """推送错误事件。"""
        queue = self._queues.get(query_id)
        if queue:
            await queue.put({
                "event": "error",
                "data": {"status": "failed", "message": message, "query_id": query_id},
            })

    async def send_done(self, query_id: str) -> None:
        """发送流结束信号。"""
        queue = self._queues.get(query_id)
        if queue:
            await queue.put(None)  # 结束信号


# 全局 SSE 管理器实例
sse_manager = SSEManager()
