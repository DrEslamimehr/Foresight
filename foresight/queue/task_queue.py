"""Redis Task Queue for managing inputs to explore."""

from __future__ import annotations
import json
import logging
from typing import Any, List, Optional
import redis

logger = logging.getLogger("foresight.queue")


class RedisTaskQueue:
    def __init__(self, host="localhost", port=6379, db=0,
                 queue_name="foresight:inputs", visited_set="foresight:visited"):
        self.queue_name, self.visited_set = queue_name, visited_set
        try:
            self._redis = redis.Redis(host=host, port=port, db=db,
                                      decode_responses=True, socket_connect_timeout=10)
            self._redis.ping()
            logger.info(f"Connected to Redis at {host}:{port}")
        except (redis.ConnectionError, Exception) as e:
            logger.warning(f"Redis unavailable: {e}. Using in-memory fallback.")
            self._redis = None
            self._mq: List[str] = []
            self._mv: set = set()

    def push(self, data):
        s = json.dumps(data)
        if self._redis: self._redis.rpush(self.queue_name, s)
        else: self._mq.append(s)

    def pop(self):
        d = self._redis.lpop(self.queue_name) if self._redis else (self._mq.pop(0) if self._mq else None)
        return json.loads(d) if d else None

    def is_empty(self):
        return (self._redis.llen(self.queue_name)==0) if self._redis else len(self._mq)==0

    def size(self):
        return self._redis.llen(self.queue_name) if self._redis else len(self._mq)

    def mark_visited(self, sig):
        if self._redis: self._redis.sadd(self.visited_set, sig)
        else: self._mv.add(sig)

    def is_visited(self, sig):
        return self._redis.sismember(self.visited_set, sig) if self._redis else sig in self._mv

    def clear(self):
        if self._redis: self._redis.delete(self.queue_name); self._redis.delete(self.visited_set)
        else: self._mq.clear(); self._mv.clear()

    def get_visited_count(self):
        return self._redis.scard(self.visited_set) if self._redis else len(self._mv)
