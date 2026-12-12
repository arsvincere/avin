# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from dataclasses import dataclass

import pytest
from avin.core.bus import Bus
from avin.domain.id import Id


@dataclass(frozen=True)
class _Cmd:
    val: int


@dataclass(frozen=True)
class _Event:
    msg: str


@dataclass(frozen=True)
class _Req:
    request_id: Id
    query: str


@dataclass(frozen=True)
class _Resp:
    request_id: Id
    answer: str


def test_bus_commands_registration_and_dispatch() -> None:
    bus = Bus()
    received: list[_Cmd] = []

    with pytest.raises(
        LookupError, match="No command handler registered for _Cmd"
    ):
        bus.send(_Cmd(1))

    bus.register(_Cmd, received.append)

    with pytest.raises(
        ValueError, match="Handler already registered for _Cmd"
    ):
        bus.register(_Cmd, received.append)

    bus.send(_Cmd(42))
    assert received == [_Cmd(42)]

    bus.unregister(_Cmd)
    with pytest.raises(LookupError, match="No handler registered for _Cmd"):
        bus.unregister(_Cmd)


def test_bus_events_pub_sub_and_reentrant_queue() -> None:
    bus = Bus()
    log: list[str] = []

    # Публикация без подписчиков — безопасный no-op
    bus.publish(_Event("ignored"))

    def _first(ev: _Event) -> None:
        log.append(f"first:{ev.msg}")
        if ev.msg == "start":
            bus.send(_Cmd(10))

    def _second(ev: _Event) -> None:
        log.append(f"second:{ev.msg}")

    bus.subscribe(_Event, _first)
    bus.subscribe(_Event, _second)

    with pytest.raises(
        ValueError, match="Handler already subscribed to _Event"
    ):
        bus.subscribe(_Event, _first)

    bus.register(_Cmd, lambda cmd: log.append(f"cmd:{cmd.val}"))

    # Реентерабельный вызов: _Cmd должен выполниться ПОСЛЕ завершения
    # всех подписчиков _Event
    bus.publish(_Event("start"))
    assert log == ["first:start", "second:start", "cmd:10"]

    bus.unsubscribe(_Event, _first)
    bus.unsubscribe(_Event, _second)
    with pytest.raises(
        LookupError, match="Handler is not subscribed to _Event"
    ):
        bus.unsubscribe(_Event, _first)


def test_bus_requests_responses_and_errors() -> None:
    bus = Bus()
    req_id = Id.new()
    req = _Req(request_id=req_id, query="ping")
    answers: list[str] = []

    # Запрос без обработчика кидает LookupError и очищает _pending_requests
    with pytest.raises(
        LookupError, match="No request handler registered for _Req"
    ):
        bus.request(req, lambda r: answers.append(r.answer))  # type: ignore

    # Ответ на неизвестный request_id кидает LookupError
    with pytest.raises(
        LookupError, match=f"No pending request found for id '{req_id}'"
    ):
        bus.response(_Resp(request_id=req_id, answer="orphan"))

    def _handle_req(r: _Req) -> None:
        bus.response(_Resp(request_id=r.request_id, answer=f"pong:{r.query}"))

    bus.register_request(_Req, _handle_req)
    with pytest.raises(
        ValueError, match="Request handler already registered for _Req"
    ):
        bus.register_request(_Req, _handle_req)

    # Дубликат request_id при активном ожидающем запросе запрещён
    bus.unregister_request(_Req)
    bus.register_request(_Req, lambda _: None)
    bus.request(req, lambda r: answers.append(r.answer))  # type: ignore
    with pytest.raises(
        ValueError, match=f"Request with id '{req_id}' is already pending"
    ):
        bus.request(req, lambda r: answers.append(r.answer))  # type: ignore

    bus.clear()

    # Полный цикл request -> response
    bus.register_request(_Req, _handle_req)
    r2 = _Req(request_id=Id.new(), query="hello")
    bus.request(r2, lambda resp: answers.append(resp.answer))  # type: ignore
    assert answers == ["pong:hello"]

    bus.unregister_request(_Req)
    with pytest.raises(
        LookupError, match="No request handler registered for _Req"
    ):
        bus.unregister_request(_Req)
