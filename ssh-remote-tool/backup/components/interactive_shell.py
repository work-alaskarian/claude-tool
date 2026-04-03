#!/usr/bin/env python3
"""
Interactive Shell Support for SSH MCP Server
Provides PTY allocation and streaming I/O for interactive sessions
"""

import signal
import threading
import time
from typing import Optional, Callable, Tuple, List
from dataclasses import dataclass
from enum import Enum


class TerminalSize(Enum):
    """Standard terminal sizes"""
    DEFAULT = (80, 24)
    LARGE = (132, 43)
    WIDE = (200, 50)
    TALL = (80, 50)


@dataclass
class TerminalConfig:
    """
    Terminal configuration

    Attributes:
        rows: Number of rows
        cols: Number of columns
        encoding: Character encoding
        echo: Enable local echo
        newline_mode: Newline handling mode
    """
    rows: int = 24
    cols: int = 80
    encoding: str = 'utf-8'
    echo: bool = True
    newline_mode: str = 'lf'  # 'lf' or 'crlf'


class StreamProcessor:
    """
    Process stdin/stdout/stderr streams for interactive sessions

    This class handles:
    - Stream multiplexing
    - Encoding/decoding
    - Buffer management
    - Flow control
    """

    def __init__(self, encoding: str = 'utf-8', buffer_size: int = 65536):
        """
        Initialize stream processor

        Args:
            encoding: Character encoding
            buffer_size: Buffer size in bytes
        """
        self.encoding = encoding
        self.buffer_size = buffer_size
        self._stdin_buffer: bytearray = bytearray()
        self._stdout_buffer: bytearray = bytearray()
        self._stderr_buffer: bytearray = bytearray()

    def write_stdin(self, data: str) -> int:
        """Write to stdin buffer"""
        encoded = data.encode(self.encoding)
        self._stdin_buffer.extend(encoded)
        return len(encoded)

    def read_stdin(self, size: Optional[int] = None) -> bytes:
        """Read from stdin buffer"""
        if size is None:
            data = bytes(self._stdin_buffer)
            self._stdin_buffer.clear()
            return data
        else:
            data = bytes(self._stdin_buffer[:size])
            del self._stdin_buffer[:size]
            return data

    def write_stdout(self, data: bytes) -> int:
        """Write to stdout buffer"""
        self._stdout_buffer.extend(data)
        return len(data)

    def write_stderr(self, data: bytes) -> int:
        """Write to stderr buffer"""
        self._stderr_buffer.extend(data)
        return len(data)

    def read_stdout(self, decode: bool = True) -> str:
        """Read and decode stdout buffer"""
        data = bytes(self._stdout_buffer)
        self._stdout_buffer.clear()
        return data.decode(self.encoding, errors='ignore') if decode else data

    def read_stderr(self, decode: bool = True) -> str:
        """Read and decode stderr buffer"""
        data = bytes(self._stderr_buffer)
        self._stderr_buffer.clear()
        return data.decode(self.encoding, errors='ignore') if decode else data

    def has_stdout_data(self) -> bool:
        """Check if stdout has data"""
        return len(self._stdout_buffer) > 0

    def has_stderr_data(self) -> bool:
        """Check if stderr has data"""
        return len(self._stderr_buffer) > 0

    def clear(self):
        """Clear all buffers"""
        self._stdin_buffer.clear()
        self._stdout_buffer.clear()
        self._stderr_buffer.clear()


class InteractiveShell:
    """
    Interactive SSH shell with PTY support

    This class provides:
    - True terminal emulation with PTY
    - Proper I/O streaming
    - Terminal size management
    - Signal handling
    - Encoding management

    Note: This is a simplified implementation that works with Paramiko's
    channel-based shell. For full PTY support on Unix systems, additional
    platform-specific code would be needed.

    Example:
        >>> shell = InteractiveShell(ssh_client)
        >>> shell.start()
        >>> shell.write("ls -la\\n")
        >>> output = shell.read()
        >>> shell.close()
    """

    def __init__(
        self,
        ssh_client,
        config: Optional[TerminalConfig] = None,
        on_output: Optional[Callable[[str], None]] = None,
        on_error: Optional[Callable[[str], None]] = None
    ):
        """
        Initialize interactive shell

        Args:
            ssh_client: Paramiko SSHClient instance
            config: Terminal configuration
            on_output: Callback for stdout output
            on_error: Callback for stderr output
        """
        self.ssh_client = ssh_client
        self.config = config or TerminalConfig()
        self.on_output = on_output
        self.on_error = on_error

        self.channel = None
        self._running = False
        self._read_thread: Optional[threading.Thread] = None
        self._output_buffer: List[str] = []
        self._error_buffer: List[str] = []
        self._stream_processor = StreamProcessor(
            encoding=self.config.encoding
        )

    def start(self, term: str = 'xterm-256color') -> bool:
        """
        Start interactive shell session

        Args:
            term: Terminal type to emulate

        Returns:
            True if started successfully
        """
        try:
            # Invoke shell with PTY
            self.channel = self.ssh_client.invoke_shell()

            # Set terminal size
            self.resize(self.config.rows, self.config.cols)

            # Set terminal type
            self.channel.send(f"export TERM={term}\n")

            self._running = True

            # Start read thread
            self._read_thread = threading.Thread(
                target=self._read_loop,
                daemon=True,
                name="ShellReadThread"
            )
            self._read_thread.start()

            return True
        except Exception as e:
            print(f"Failed to start shell: {e}")
            return False

    def resize(self, rows: int, cols: int) -> bool:
        """
        Resize terminal window

        Args:
            rows: Number of rows
            cols: Number of columns

        Returns:
            True if resized successfully
        """
        if not self.channel:
            return False

        try:
            self.channel.resize_pty(width=cols, height=rows)
            self.config.rows = rows
            self.config.cols = cols
            return True
        except Exception as e:
            print(f"Failed to resize terminal: {e}")
            return False

    def write(self, data: str) -> int:
        """
        Write data to shell stdin

        Args:
            data: String to write

        Returns:
            Number of bytes written
        """
        if not self.channel or not self._running:
            return 0

        try:
            encoded = data.encode(self.config.encoding)
            self.channel.send(encoded)
            return len(encoded)
        except Exception as e:
            print(f"Failed to write to shell: {e}")
            return 0

    def read(self, timeout: float = 0.1) -> str:
        """
        Read pending output from buffer

        Args:
            timeout: Read timeout in seconds (not used in buffered mode)

        Returns:
            Output string
        """
        output = ''.join(self._output_buffer)
        self._output_buffer.clear()
        return output

    def read_error(self) -> str:
        """
        Read pending error output from buffer

        Returns:
            Error output string
        """
        output = ''.join(self._error_buffer)
        self._error_buffer.clear()
        return output

    def send_signal(self, sig: signal.Signals) -> bool:
        """
        Send signal to remote process

        Args:
            sig: Signal number (e.g., signal.SIGINT)

        Returns:
            True if sent successfully
        """
        if not self.channel or not self._running:
            return False

        try:
            # Convert signal to character
            if sig == signal.SIGINT:
                self.channel.send(b'\x03')  # Ctrl+C
            elif sig == signal.SIGEOF:  # type: ignore
                self.channel.send(b'\x04')  # Ctrl+D
            elif sig == signal.SIGQUIT:
                self.channel.send(b'\x1c')  # Ctrl+\
            elif sig == signal.SIGTSTP:
                self.channel.send(b'\x1a')  # Ctrl+Z
            else:
                return False

            return True
        except Exception as e:
            print(f"Failed to send signal: {e}")
            return False

    def send_interrupt(self) -> bool:
        """Send Ctrl+C (SIGINT) to the remote process"""
        return self.send_signal(signal.SIGINT)

    def send_eof(self) -> bool:
        """Send Ctrl+D (EOF) to the remote process"""
        return self.send_signal(signal.SIGEOF)  # type: ignore

    def close(self):
        """Close shell session"""
        self._running = False

        if self._read_thread:
            self._read_thread.join(timeout=1.0)

        if self.channel:
            self.channel.close()
            self.channel = None

    def _read_loop(self):
        """Background thread to read output"""
        while self._running and self.channel:
            try:
                # Check if data is available
                if self.channel.recv_ready():
                    data = self.channel.recv(4096)
                    if data:
                        output = data.decode(self.config.encoding, errors='ignore')
                        self._output_buffer.append(output)
                        self._stream_processor.write_stdout(data)

                        if self.on_output:
                            try:
                                self.on_output(output)
                            except Exception:
                                pass

                # Check for stderr
                if self.channel.recv_stderr_ready():
                    data = self.channel.recv_stderr(4096)
                    if data:
                        error = data.decode(self.config.encoding, errors='ignore')
                        self._error_buffer.append(error)
                        self._stream_processor.write_stderr(data)

                        if self.on_error:
                            try:
                                self.on_error(error)
                            except Exception:
                                pass

                # Small sleep to prevent busy waiting
                time.sleep(0.01)

            except Exception as e:
                # Connection closed or error
                break

    @property
    def is_active(self) -> bool:
        """Check if shell is active"""
        return self._running and self.channel is not None

    @property
    def exit_status(self) -> Optional[int]:
        """Get shell exit status if closed"""
        if self.channel and self.channel.exit_status_ready():
            return self.channel.recv_exit_status()
        return None


class ShellSession:
    """
    Complete shell session with lifecycle management

    This class combines InteractiveShell with session tracking and
    provides a high-level interface for shell operations.

    Example:
        >>> session = ShellSession(ssh_client)
        >>> session.start()
        >>> session.execute_command("ls -la")
        >>> output = session.get_output()
        >>> session.close()
    """

    def __init__(
        self,
        ssh_client,
        session_id: str,
        config: Optional[TerminalConfig] = None
    ):
        """
        Initialize shell session

        Args:
            ssh_client: Paramiko SSHClient instance
            session_id: Unique session identifier
            config: Terminal configuration
        """
        self.session_id = session_id
        self.ssh_client = ssh_client
        self.config = config or TerminalConfig()
        self.shell: Optional[InteractiveShell] = None
        self._command_history: List[str] = []

    def start(self) -> bool:
        """Start the shell session"""
        self.shell = InteractiveShell(
            self.ssh_client,
            self.config,
            on_output=self._on_output,
            on_error=self._on_error
        )
        return self.shell.start()

    def execute_command(self, command: str) -> bool:
        """
        Execute a command in the shell

        Args:
            command: Command to execute

        Returns:
            True if command was sent successfully
        """
        if not self.shell or not self.shell.is_active:
            return False

        self._command_history.append(command)
        return self.shell.write(command + '\n') > 0

    def get_output(self) -> str:
        """Get current output buffer"""
        if self.shell:
            return self.shell.read()
        return ""

    def get_error(self) -> str:
        """Get current error buffer"""
        if self.shell:
            return self.shell.read_error()
        return ""

    def resize_terminal(self, rows: int, cols: int) -> bool:
        """Resize the terminal"""
        if self.shell:
            return self.shell.resize(rows, cols)
        return False

    def send_interrupt(self) -> bool:
        """Send interrupt signal (Ctrl+C)"""
        if self.shell:
            return self.shell.send_interrupt()
        return False

    def close(self):
        """Close the shell session"""
        if self.shell:
            self.shell.close()
            self.shell = None

    def _on_output(self, data: str):
        """Handle stdout output"""
        pass  # Can be overridden or used for callbacks

    def _on_error(self, data: str):
        """Handle stderr output"""
        pass  # Can be overridden or used for callbacks

    @property
    def is_active(self) -> bool:
        """Check if session is active"""
        return self.shell is not None and self.shell.is_active

    @property
    def command_history(self) -> List[str]:
        """Get command history"""
        return self._command_history.copy()
