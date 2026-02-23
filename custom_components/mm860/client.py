"""Async UDP client for the Mantel Mount MM860."""
from __future__ import annotations

import asyncio
import logging

from .const import RESPONSE_TIMEOUT

_LOGGER = logging.getLogger(__name__)


class MM860Client:
    """UDP client for communicating with the MM860 mount controller."""

    def __init__(self, host: str, port: int = 81) -> None:
        self._host = host
        self._port = port

    def close(self) -> None:
        """Close any held resources. No-op until persistent sockets are added."""

    async def send_command(self, command: str, expect_reply: bool = False) -> str | None:
        """Send an ASCII command to the MM860 and optionally wait for a reply.

        Commands are sent as: MM<command><params>\\r
        Replies echo the command prefix: MM<command><results>\\r
        """
        if not command:
            raise ValueError("command must be a non-empty string")
        loop = asyncio.get_running_loop()
        future: asyncio.Future[str] = loop.create_future()
        host = self._host  # capture for source-address filtering in closure
        # Command letter is always the first character (e.g. "Q", "R" from "R0", "G").
        # Replies echo the same letter: "MMQ...", "MMR...", "MMG...".
        expected_prefix = f"MM{command[0]}"

        class _Protocol(asyncio.DatagramProtocol):
            def datagram_received(self, data: bytes, addr: tuple) -> None:
                if addr[0] != host:
                    # Ignore datagrams from unexpected senders.
                    return
                try:
                    decoded = data.decode("ascii").strip()
                except UnicodeDecodeError as exc:
                    if not future.done():
                        future.set_exception(exc)
                    return
                if not decoded.startswith(expected_prefix):
                    _LOGGER.debug(
                        "MM860: ignoring reply with unexpected prefix (got '%.10s', expected '%s')",
                        decoded, expected_prefix,
                    )
                    return
                if not future.done():
                    future.set_result(decoded)

            def error_received(self, exc: Exception) -> None:
                if not future.done():
                    future.set_exception(exc)

            def connection_lost(self, exc: Exception | None) -> None:
                if not future.done():
                    if exc is not None:
                        future.set_exception(exc)
                    else:
                        future.cancel()

        transport = None
        try:
            transport, _ = await loop.create_datagram_endpoint(
                _Protocol,
                remote_addr=(self._host, self._port),
            )
            message = f"MM{command}\r".encode("ascii")
            transport.sendto(message)

            if expect_reply:
                return await asyncio.wait_for(future, timeout=RESPONSE_TIMEOUT)
            return None

        except asyncio.TimeoutError:
            _LOGGER.debug(
                "Timeout waiting for response to MM%s from %s:%d",
                command, self._host, self._port,
            )
            return None
        except OSError as err:
            _LOGGER.error(
                "Network error communicating with MM860 at %s:%d: %s",
                self._host, self._port, err,
            )
            return None
        finally:
            if transport is not None:
                transport.close()

    # ---------------------------------------------------------------------------
    # Status
    # ---------------------------------------------------------------------------

    async def query_status(self) -> dict | None:
        """Send MMQ and return a parsed status dict, or None on failure."""
        response = await self.send_command("Q", expect_reply=True)
        if response is None:
            return None
        return self._parse_status(response)

    def _parse_status(self, response: str) -> dict | None:
        """Parse the MMQ response CSV into a structured dict.

        Documented field order (newer firmware may append additional fields):
          0  fault          fault code (int)
          1  elevation      degrees (float), 0 = stowed
          2  azimuth        degrees (float), negative = facing viewer left
          3  left_actuator  encoder count 0-6000 (int)
          4  right_actuator encoder count 0-6000 (int)
          5  memory_index   last recalled memory 0-3 (int)
          6  temperature    °C (float)
          7  tv_state       0=off, 1=on (bool)
          8  last_event     1=RF, 2=serial, 3=temp, 4=TV current (int)
          9  firmware       version string
          10 lost           0=valid, 1=position unknown (bool)
          11 tv_current     (float, optional)
          12 left_at_limit  (bool, optional)
          13 right_at_limit (bool, optional)
          14 left_motor_current  (float, optional)
          15 right_motor_current (float, optional)
        """
        if not response.startswith("MMQ"):
            _LOGGER.warning("Unexpected MM860 response (expected MMQ...): %s", response)
            return None

        raw = response[3:]  # strip "MMQ" prefix
        parts = raw.split(",")

        def _int(idx: int, default: int = 0) -> int:
            try:
                return int(parts[idx]) if len(parts) > idx else default
            except ValueError:
                _LOGGER.warning("MM860: Cannot parse field %d as int in response '%s'", idx, raw)
                return default

        def _float(idx: int, default: float = 0.0) -> float:
            try:
                return float(parts[idx]) if len(parts) > idx else default
            except ValueError:
                _LOGGER.warning("MM860: Cannot parse field %d as float in response '%s'", idx, raw)
                return default

        def _opt_float(idx: int) -> float | None:
            if len(parts) <= idx:
                return None
            try:
                return float(parts[idx])
            except ValueError:
                _LOGGER.warning("MM860: Cannot parse field %d as float in response '%s'", idx, raw)
                return None

        def _bool(idx: int, default: bool = False) -> bool:
            try:
                return bool(int(parts[idx])) if len(parts) > idx else default
            except ValueError:
                _LOGGER.warning("MM860: Cannot parse field %d as bool in response '%s'", idx, raw)
                return default

        def _str(idx: int, default: str = "") -> str:
            return parts[idx].strip() if len(parts) > idx else default

        return {
            "fault": _int(0),
            "elevation": _float(1),
            "azimuth": _float(2),
            "left_actuator": _int(3),
            "right_actuator": _int(4),
            "memory_index": _int(5),
            "temperature": _float(6),
            "tv_state": _bool(7),
            "last_event": _int(8),
            "firmware": _str(9),
            "lost": _bool(10),
            "tv_current": _opt_float(11),
            "left_at_limit": _bool(12),
            "right_at_limit": _bool(13),
            "left_motor_current": _opt_float(14),
            "right_motor_current": _opt_float(15),
        }

    # ---------------------------------------------------------------------------
    # Movement commands
    # ---------------------------------------------------------------------------

    async def stow(self) -> None:
        """Move mount to stowed (home) position."""
        await self.send_command("R0")

    async def recall_memory(self, index: int) -> None:
        """Move mount to a saved memory position (1-3)."""
        if not 1 <= index <= 3:
            raise ValueError(f"Memory index must be 1-3, got {index}")
        await self.send_command(f"R{index}")

    async def save_memory(self, index: int) -> None:
        """Save current position to memory slot (1-3)."""
        if not 1 <= index <= 3:
            raise ValueError(f"Memory index must be 1-3, got {index}")
        await self.send_command(f"S{index}")

    async def move_to(self, elevation: float, azimuth: float) -> None:
        """Move mount to an absolute elevation and azimuth (degrees).

        The :.0f format produces integer strings (e.g. "P90,-45"), which the
        MM860 firmware accepts per the protocol spec. The device also returns
        integer-style values in its MMQ status response, confirming this format.
        """
        await self.send_command(f"P{elevation:.0f},{azimuth:.0f}")

    async def jog(self, direction: int) -> None:
        """Jog the mount in a direction.

        0=stop, 1=right, 2=up, 3=left, 4=down,
        5=left extend, 6=left retract, 7=right extend, 8=right retract
        """
        if not 0 <= direction <= 8:
            raise ValueError(f"Jog direction must be 0-8, got {direction}")
        await self.send_command(f"J{direction}")

    # ---------------------------------------------------------------------------
    # Configuration / utility commands
    # ---------------------------------------------------------------------------

    async def set_alps(self, enabled: bool) -> None:
        """Enable (True) or disable (False) Auto Lowering Power Sensing (ALPS)."""
        await self.send_command(f"E{1 if enabled else 0}")

    async def clear_fault(self) -> None:
        """Clear the current fault status."""
        await self.send_command("C")

    async def get_limits(self) -> dict | None:
        """Query azimuth/elevation limits. Returns dict or None on failure."""
        response = await self.send_command("G", expect_reply=True)
        if response is None or not response.startswith("MMG"):
            return None
        parts = response[3:].split(",")
        try:
            return {
                "left_limit": float(parts[0]),
                "right_limit": float(parts[1]),
                "lower_limit": float(parts[2]),
            }
        except (IndexError, ValueError) as err:
            _LOGGER.error("Failed to parse MM860 limits '%s': %s", response, err)
            return None
