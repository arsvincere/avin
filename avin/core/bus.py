# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import enum
import logging
from collections import defaultdict, deque
from collections.abc import Callable
from typing import Any, Protocol

from avin.core.id import Id
from avin.core.types import unpack_types

log = logging.getLogger(__name__)


class Request(Protocol):
    @property
    def request_id(self) -> Id: ...


class Response(Protocol):
    @property
    def request_id(self) -> Id: ...


class Bus:
    def __init__(self) -> None:
        self._handlers: _Handlers = {}
        self._subscribers: _Subs = defaultdict(list)
        self._req_handlers: _ReqHandlers = {}
        self._pending_requests: _PendingReq = {}

        self._queue: deque[tuple[_Kind, Any]] = deque()
        self._dispatching = False

    def register[T](
        self,
        msg_type: type[T],
        handler: Callable[[T], None],
    ) -> None:
        if msg_type in self._handlers:
            raise ValueError(
                f"Handler already registered for {msg_type.__name__}"
            )

        self._handlers[msg_type] = handler

    def unregister[T](self, msg_type: type[T]) -> None:
        if msg_type not in self._handlers:
            raise LookupError(
                f"No handler registered for {msg_type.__name__}"
            )

        del self._handlers[msg_type]

    def check_group(self, group: Any) -> None:
        expected = set(unpack_types(group))
        missing = [t.__name__ for t in expected if t not in self._handlers]
        if missing:
            raise ValueError(f"Missing handlers for {group}: {missing}")

    def subscribe[T](
        self,
        msg_type: type[T],
        handler: Callable[[T], None],
    ) -> None:
        subs = self._subscribers[msg_type]
        if handler in subs:
            raise ValueError(
                f"Handler already subscribed to {msg_type.__name__}"
            )

        subs.append(handler)

    def unsubscribe[T](
        self,
        msg_type: type[T],
        handler: Callable[[T], None],
    ) -> None:
        subs = self._subscribers.get(msg_type)
        if subs is None or handler not in subs:
            raise LookupError(
                f"Handler is not subscribed to {msg_type.__name__}"
            )

        subs.remove(handler)
        if not subs:
            del self._subscribers[msg_type]

    def register_request[T: Request](
        self,
        req_type: type[T],
        handler: Callable[[T], None],
    ) -> None:
        if req_type in self._req_handlers:
            raise ValueError(
                f"Request handler already registered for {req_type.__name__}"
            )

        self._req_handlers[req_type] = handler

    def unregister_request[T: Request](self, req_type: type[T]) -> None:
        if req_type not in self._req_handlers:
            raise LookupError(
                f"No request handler registered for {req_type.__name__}"
            )

        del self._req_handlers[req_type]

    def send(self, msg: object) -> None:
        log.debug(f"Bus send: {msg}")
        self._enqueue(_Kind.SEND, msg)

    def publish(self, msg: object) -> None:
        log.debug(f"Bus publish: {msg}")
        self._enqueue(_Kind.PUBLISH, msg)

    def request[T: Response](
        self,
        req: Request,
        callback: Callable[[T], None],
    ) -> None:
        req_id = req.request_id
        if req_id in self._pending_requests:
            raise ValueError(f"Request with id '{req_id}' is already pending")

        self._pending_requests[req_id] = callback
        self._enqueue(_Kind.REQUEST, req)

    def response(self, resp: Response) -> None:
        self._enqueue(_Kind.RESPONSE, resp)

    def clear(self) -> None:
        self._handlers.clear()
        self._subscribers.clear()
        self._req_handlers.clear()
        self._pending_requests.clear()
        self._queue.clear()
        self._dispatching = False

    def _enqueue(self, kind: _Kind, item: object) -> None:
        self._queue.append((kind, item))
        if self._dispatching:
            return

        self._dispatching = True
        try:
            while self._queue:
                next_kind, next_item = self._queue.popleft()
                self._dispatch(next_kind, next_item)
        except BaseException:
            self._queue.clear()
            raise
        finally:
            self._dispatching = False

    def _dispatch(self, kind: _Kind, item: Any) -> None:
        item_type: type[Any] = type(item)  # pyright: ignore
        match kind:
            case _Kind.SEND:
                handler = self._handlers.get(item_type)
                if handler is None:
                    raise LookupError(
                        "No command handler registered for "
                        f"{item_type.__name__}"
                    )
                handler(item)

            case _Kind.PUBLISH:
                subs = self._subscribers.get(item_type)
                if not subs:
                    return
                for handler in tuple(subs):
                    handler(item)

            case _Kind.REQUEST:
                handler = self._req_handlers.get(item_type)
                if handler is None:
                    self._pending_requests.pop(item.request_id, None)
                    raise LookupError(
                        "No request handler registered for "
                        f"{item_type.__name__}"
                    )
                handler(item)

            case _Kind.RESPONSE:
                callback = self._pending_requests.pop(item.request_id, None)
                if callback is None:
                    raise LookupError(
                        f"No pending request found for id '{item.request_id}'"
                    )
                callback(item)


class _Kind(enum.IntEnum):
    SEND = enum.auto()
    PUBLISH = enum.auto()
    REQUEST = enum.auto()
    RESPONSE = enum.auto()


type _Handlers = dict[type[Any], Callable[[Any], None]]
type _Subs = defaultdict[type[Any], list[Callable[[Any], None]]]
type _ReqHandlers = dict[type[Any], Callable[[Any], None]]
type _PendingReq = dict[Id, Callable[[Any], None]]
