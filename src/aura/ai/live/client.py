"""Gemini Live API client managing real-time bidirectional streaming, persistent sessions, and tool calling."""

import asyncio
import base64
import logging
import threading
import time
from typing import Any, Awaitable, Callable, Optional
from google import genai
from google.genai import types

from aura.ai.live.config import (
    DEFAULT_LIVE_MODEL,
    DEFAULT_VOICE_NAME,
    LOCKED_VOICE_NAME,
    AUDIO_INPUT_MIME_TYPE,
    GeminiLiveConfig,
)
from aura.stt.credentials import get_gemini_api_key

logger = logging.getLogger(__name__)


class GeminiLiveClient:
    """Manages persistent WebSocket connection to Gemini Live API across multiple conversational turns."""

    def __init__(
        self,
        config: Optional[GeminiLiveConfig] = None,
        api_key: Optional[str] = None,
        tools: Optional[list[types.Tool]] = None,
        on_session_ready: Optional[Callable[[], None]] = None,
        on_input_transcript: Optional[Callable[[str], None]] = None,
        on_output_transcript: Optional[Callable[[str], None]] = None,
        on_audio_chunk: Optional[Callable[[bytes], None]] = None,
        on_turn_complete: Optional[Callable[[], None]] = None,
        on_interrupted: Optional[Callable[[], None]] = None,
        on_tool_call: Optional[Callable[[list[types.FunctionCall]], Awaitable[list[types.FunctionResponse]]]] = None,
        on_error: Optional[Callable[[str], None]] = None,
        on_close: Optional[Callable[[], None]] = None,
    ) -> None:
        self.config = config or GeminiLiveConfig()
        if not getattr(self.config, "voice_name", None):
            self.config.voice_name = LOCKED_VOICE_NAME
        self._api_key = api_key
        self.tools = tools
        self.on_session_ready = on_session_ready
        self.on_input_transcript = on_input_transcript
        self.on_output_transcript = on_output_transcript
        self.on_audio_chunk = on_audio_chunk
        self.on_turn_complete = on_turn_complete
        self.on_interrupted = on_interrupted
        self.on_tool_call = on_tool_call
        self.on_error = on_error
        self.on_close = on_close

        self._client: Optional[genai.Client] = None
        self._session = None
        self._is_connected: bool = False
        self._generation: int = 0
        self._lock = threading.RLock()

        # Dedicated background asyncio loop
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._loop_thread: Optional[threading.Thread] = None
        self._receive_task: Optional[asyncio.Task] = None
        self._session_ctx = None

    @property
    def is_connected(self) -> bool:
        """Return True if Live session is actively connected."""
        with self._lock:
            return self._is_connected

    def _ensure_event_loop(self) -> asyncio.AbstractEventLoop:
        """Ensure dedicated background asyncio loop thread is running."""
        with self._lock:
            if self._loop is None or not self._loop.is_running():
                self._loop = asyncio.new_event_loop()
                self._loop_thread = threading.Thread(
                    target=self._run_loop,
                    args=(self._loop,),
                    name="AuraGeminiLiveLoop",
                    daemon=True,
                )
                self._loop_thread.start()
            return self._loop

    def _run_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        """Background thread target running the asyncio loop."""
        asyncio.set_event_loop(loop)
        try:
            loop.run_forever()
        finally:
            loop.close()

    def connect(self) -> None:
        """Initiate asynchronous connection to Gemini Live session."""
        with self._lock:
            self._generation += 1
            gen = self._generation

        loop = self._ensure_event_loop()
        asyncio.run_coroutine_threadsafe(self._async_connect(gen), loop)

    async def _async_connect(self, generation: int) -> None:
        """Establish Gemini Live WebSocket connection and start persistent receive loop."""
        try:
            api_key = self._api_key or get_gemini_api_key()
            if not api_key:
                err_msg = "Gemini API key not configured. Run 'aura-configure-gemini'"
                print(f"[GeminiLive] Error: {err_msg}")
                if self.on_error:
                    self.on_error(err_msg)
                return

            self._client = genai.Client(api_key=api_key, http_options={"api_version": "v1alpha"})

            # Build LiveConnectConfig with audio output, locked voice (Aoede), and tools
            voice_to_use = getattr(self.config, "voice_name", None) or LOCKED_VOICE_NAME
            live_config = types.LiveConnectConfig(
                response_modalities=["AUDIO"],
                speech_config=types.SpeechConfig(
                    voice_config=types.VoiceConfig(
                        prebuilt_voice_config=types.PrebuiltVoiceConfig(
                            voice_name=voice_to_use
                        )
                    )
                ),
                system_instruction=types.Content(
                    parts=[types.Part.from_text(text=self.config.system_instruction)]
                ),
                temperature=self.config.temperature,
                tools=self.tools,
                input_audio_transcription={} if self.config.enable_input_transcription else None,
                output_audio_transcription={} if self.config.enable_output_transcription else None,
            )

            # Extract registered function names for safe startup diagnostic
            func_names: list[str] = []
            if self.tools:
                for tool in self.tools:
                    fds = getattr(tool, "function_declarations", None)
                    if fds:
                        for fd in fds:
                            name = getattr(fd, "name", None)
                            if not name and isinstance(fd, dict):
                                name = fd.get("name")
                            if name:
                                func_names.append(name)

            if func_names:
                print(f"[GeminiLive] Registered functions ({len(func_names)}): {', '.join(func_names)}")
            else:
                print("[GeminiLive] Registered functions (0): none")

            # Connect to live context with automatic retry for transient handshake delays
            max_attempts = 3
            last_err = None
            for attempt in range(1, max_attempts + 1):
                try:
                    with self._lock:
                        if generation != self._generation:
                            return
                    print(f"[GeminiLive] Connecting to {self.config.model} (voice: {voice_to_use}) [attempt {attempt}/{max_attempts}]...")
                    start_time = time.perf_counter()

                    self._session_ctx = self._client.aio.live.connect(
                        model=self.config.model,
                        config=live_config,
                    )
                    self._session = await self._session_ctx.__aenter__()
                    elapsed = time.perf_counter() - start_time
                    print(f"[GeminiLive] Live session connected in {elapsed:.2f}s.")
                    break
                except Exception as ex:
                    last_err = ex
                    if attempt < max_attempts:
                        print(f"[GeminiLive] Handshake attempt {attempt} failed: {ex}. Retrying in 1.0s...")
                        await asyncio.sleep(1.0)
                    else:
                        raise ex

            with self._lock:
                if generation != self._generation:
                    # Discard if obsolete generation
                    await self._session_ctx.__aexit__(None, None, None)
                    return
                self._is_connected = True

            if self.on_session_ready:
                self.on_session_ready()

            # Start persistent message receive loop
            self._receive_task = asyncio.create_task(self._receive_loop(self._session, generation))

        except Exception as e:
            with self._lock:
                self._is_connected = False
            err_str = str(e)
            if "503" in err_str or "UNAVAILABLE" in err_str:
                user_msg = "Gemini Live service temporarily unavailable (503)."
            elif "403" in err_str or "API_KEY_INVALID" in err_str:
                user_msg = "Invalid Gemini API key. Run 'aura-configure-gemini'"
            else:
                user_msg = f"Gemini Live connection failed: {e}"

            print(f"[GeminiLive] Connection error: {user_msg}")
            if self.on_error:
                self.on_error(user_msg)

    async def _receive_loop(self, session, generation: int) -> None:
        """Receive streaming events persistently from Gemini Live session across multiple turns."""
        try:
            while True:
                with self._lock:
                    if generation != self._generation:
                        break

                try:
                    message = await session._receive()
                except asyncio.CancelledError:
                    break
                except Exception as e:
                    with self._lock:
                        if generation != self._generation:
                            break
                    raise e

                if message is None:
                    break

                with self._lock:
                    if generation != self._generation:
                        break

                # 1. Setup complete event
                if message.setup_complete:
                    pass

                # 2. Server content event (audio chunks, transcripts, turn status)
                if message.server_content:
                    content = message.server_content

                    # Check for server-side interruption / barge-in
                    if content.interrupted:
                        print("[GeminiLive] Server detected user interruption / barge-in.")
                        if self.on_interrupted:
                            self.on_interrupted()

                    # Check for input transcription (user speech recognized)
                    if content.input_transcription and hasattr(content.input_transcription, "text"):
                        transcript = content.input_transcription.text
                        if transcript and self.on_input_transcript:
                            self.on_input_transcript(transcript)

                    # Check for model audio and text parts
                    if content.model_turn and content.model_turn.parts:
                        for part in content.model_turn.parts:
                            # Model speech audio chunk
                            if part.inline_data and part.inline_data.data:
                                audio_bytes = part.inline_data.data
                                if isinstance(audio_bytes, str):
                                    audio_bytes = base64.b64decode(audio_bytes)
                                print(f"[AURA Audio] Gemini audio chunk received: {len(audio_bytes)} bytes")
                                if self.on_audio_chunk:
                                    self.on_audio_chunk(audio_bytes)

                            # Model text transcript (if available)
                            if part.text:
                                if self.on_output_transcript:
                                    self.on_output_transcript(part.text)

                    # Check for turn completion
                    if content.turn_complete:
                        if self.on_turn_complete:
                            self.on_turn_complete()

                # 3. Tool call event from Gemini
                if message.tool_call and message.tool_call.function_calls:
                    print(f"[GeminiLive] Received tool call: {message.tool_call.function_calls}")
                    if self.on_tool_call:
                        asyncio.create_task(
                            self._handle_tool_call(session, message.tool_call.function_calls, generation)
                        )

                # 4. Server GoAway notification
                if message.go_away:
                    print("[GeminiLive] Received server GoAway signal.")

        except asyncio.CancelledError:
            pass
        except Exception as e:
            with self._lock:
                if generation == self._generation:
                    print(f"[GeminiLive] Receive loop error: {e}")
                    if self.on_error:
                        self.on_error(f"Live receive error: {e}")
        finally:
            with self._lock:
                if generation == self._generation:
                    was_connected = self._is_connected
                    self._is_connected = False
                    if was_connected and self.on_close:
                        self.on_close()

    async def _handle_tool_call(
        self, session, function_calls: list[types.FunctionCall], generation: int
    ) -> None:
        """Handle function calls from Gemini, invoke coordinator, and send responses."""
        try:
            if self.on_tool_call:
                responses = await self.on_tool_call(function_calls)
                with self._lock:
                    if generation != self._generation or not self._is_connected:
                        return
                if responses:
                    print(f"[GeminiLive] Sending {len(responses)} tool response(s) back to server...")
                    await session.send_tool_response(function_responses=responses)
        except Exception as e:
            print(f"[GeminiLive] Error handling tool call: {e}")

    def send_audio(self, pcm_bytes: bytes) -> None:
        """Stream real-time 16kHz mono PCM audio bytes to the active Live session."""
        if not pcm_bytes:
            return

        with self._lock:
            if not self._is_connected or self._session is None or self._loop is None:
                return
            loop = self._loop
            session = self._session

        try:
            asyncio.run_coroutine_threadsafe(
                self._async_send_audio(session, pcm_bytes), loop
            )
        except Exception as e:
            logger.debug("Failed to dispatch send_audio: %s", e)

    async def _async_send_audio(self, session, pcm_bytes: bytes) -> None:
        """Asynchronously send audio blob to Gemini Live."""
        try:
            blob = types.Blob(data=pcm_bytes, mime_type=AUDIO_INPUT_MIME_TYPE)
            await session.send_realtime_input(audio=blob)
        except Exception as e:
            logger.debug("Error sending audio chunk: %s", e)

    def end_audio_stream(self) -> None:
        """Signal to Gemini Live that the user's spoken utterance has finished."""
        with self._lock:
            if not self._is_connected or self._session is None or self._loop is None:
                return
            loop = self._loop
            session = self._session

        try:
            asyncio.run_coroutine_threadsafe(
                self._async_end_audio_stream(session), loop
            )
        except Exception as e:
            logger.debug("Failed to dispatch end_audio_stream: %s", e)

    async def _async_end_audio_stream(self, session) -> None:
        """Asynchronously signal audio stream end and turn completion."""
        try:
            await session.send_realtime_input(audio_stream_end=True)
            await session.send_client_content(turn_complete=True)
            print("[GeminiLive] Signaled audio_stream_end and turn_complete to server.")
        except Exception as e:
            logger.debug("Error signaling audio stream end: %s", e)

    def send_text(self, text: str) -> None:
        """Send user text prompt to the active Live session."""
        if not text:
            return

        with self._lock:
            if not self._is_connected or self._session is None or self._loop is None:
                return
            loop = self._loop
            session = self._session

        try:
            asyncio.run_coroutine_threadsafe(
                self._async_send_text(session, text), loop
            )
        except Exception as e:
            logger.debug("Failed to dispatch send_text: %s", e)

    async def _async_send_text(self, session, text: str) -> None:
        """Asynchronously send user text turn to Gemini Live."""
        try:
            await session.send_realtime_input(text=text)
        except Exception as e:
            logger.debug("Error sending text turn: %s", e)

    def send_tool_response(self, function_responses: list[types.FunctionResponse]) -> None:
        """Send function responses back to the active session."""
        with self._lock:
            if not self._is_connected or self._session is None or self._loop is None:
                return
            loop = self._loop
            session = self._session

        try:
            asyncio.run_coroutine_threadsafe(
                session.send_tool_response(function_responses=function_responses), loop
            )
        except Exception as e:
            logger.debug("Failed to dispatch send_tool_response: %s", e)

    def disconnect(self) -> None:
        """Close active Live session and release resources idempotently."""
        with self._lock:
            if not self._is_connected and self._session is None:
                return
            self._generation += 1
            self._is_connected = False
            session_ctx = self._session_ctx
            self._session_ctx = None
            self._session = None
            receive_task = self._receive_task
            self._receive_task = None
            loop = self._loop

        if loop and loop.is_running():
            asyncio.run_coroutine_threadsafe(
                self._async_disconnect(session_ctx, receive_task), loop
            )

    async def _async_disconnect(self, session_ctx, receive_task) -> None:
        """Gracefully close context and cancel receive task exactly once."""
        if receive_task and not receive_task.done():
            receive_task.cancel()
        if session_ctx:
            try:
                await session_ctx.__aexit__(None, None, None)
            except Exception as e:
                logger.debug("Error during live session aexit: %s", e)
        print("[GeminiLive] Session closed.")
