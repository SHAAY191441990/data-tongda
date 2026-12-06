"""频率限制中间件。"""

import time
from collections import defaultdict

from fastapi import HTTPException, Request, status


class RateLimiter:
    """简单的内存频率限制器。每用户每分钟最多 N 次请求。"""

    def __init__(self, max_requests: int = 10, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._store: dict[str, list[float]] = defaultdict(list)

    def _clean_window(self, key: str) -> None:
        """清理超出时间窗口的旧记录。"""
        now = time.time()
        cutoff = now - self.window_seconds
        self._store[key] = [t for t in self._store[key] if t > cutoff]

    def check(self, key: str) -> bool:
        """检查是否超出频率限制。返回 True 表示允许。"""
        self._clean_window(key)
        if len(self._store[key]) >= self.max_requests:
            return False
        self._store[key].append(time.time())
        return True


# 全局限流器实例
rate_limiter = RateLimiter()


async def check_rate_limit(request: Request) -> None:
    """FastAPI 依赖: 对查询接口做频率限制。"""
    # 用用户 ID 或 IP 作为 key
    user = getattr(request.state, "user", None)
    key = str(user.id) if user else request.client.host if request.client else "unknown"

    if not rate_limiter.check(key):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="请求过于频繁，请稍后再试",
        )
