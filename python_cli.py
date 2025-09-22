"""
CLI Version of Python Command Terminal.

A command-line interface version for users who prefer terminal-only interaction.
Provides a cross-platform terminal emulator with command history, auto-completion,
system monitoring, and natural language command processing.
"""

import os
import subprocess
import psutil
import platform
import shlex
from datetime import datetime
import atexit
import json

# Constants for configuration
HISTORY_FILE_NAME = ".python_terminal_history"
MAX_HISTORY_LENGTH = 1000
MAX_COMMAND_HISTORY = 50
COMMAND_TIMEOUT_SECONDS = 30
DISPLAY_WIDTH = 70
PROGRESS_BAR_WIDTH = 50
TOP_PROCESSES_COUNT = 5

# Try to import readline, fallback for Windows
try:
    import readline
    READLINE_AVAILABLE = True
except ImportError:
    READLINE_AVAILABLE = False
    print("Note: readline not available on this system. History and autocomplete disabled.")

class CLITerminal:
    """
    A command-line terminal emulator with enhanced features.
    
    Provides a cross-platform terminal interface with command history,
    tab completion, system monitoring, and natural language processing
    for common file system operations.
    
    Attributes:
        current_directory (str): The current working directory
        command_history (list): List of executed commands with timestamps
        system_info (dict): Basic system information
    """
    
    def __init__(self):
        """
        Initialize the CLI terminal.
        
        Sets up the current directory, command history, readline functionality,
        gathers system information, and displays the welcome message.
        """
        self.current_directory = os.getcwd()
        self.command_history = []
        self.setup_readline()
        self.system_info = self.get_system_info()
        
        # Display welcome message
        self.display_welcome()
    
    def setup_readline(self):
        """
        Configure command history and tab completion using readline.
        
        Sets up persistent command history storage, enables tab completion,
        and configures readline bindings. Gracefully handles systems without
        readline support (like Windows).
        """
        if not READLINE_AVAILABLE:
            return
            
        history_file_path = os.path.join(os.path.expanduser("~"), HISTORY_FILE_NAME)
        try:
            readline.read_history_file(history_file_path)
            readline.set_history_length(MAX_HISTORY_LENGTH)
        except FileNotFoundError:
            pass
        
        atexit.register(readline.write_history_file, history_file_path)
        
        # Setup tab completion
        readline.set_completer(self.completer)
        readline.parse_and_bind('tab: complete')
    
    def completer(self, text, state):
        """
        Provide tab completion for commands and file/directory names.
        
        Args:
            text (str): The text to complete
            state (int): The completion state (0 for first call, incremented for subsequent)
            
        Returns:
            str or None: The next completion option, or None if no more options
        """
        if not READLINE_AVAILABLE:
            return None
            
        # Available built-in commands
        available_commands = [
            'pwd', 'cd', 'ls', 'dir', 'mkdir', 'rm', 'rmdir', 'del', 
            'help', 'clear', 'history', 'monitor', 'system', 'exit', 'quit'
        ]
        
        # Get files and directories in current directory for completion
        try:
            filesystem_items = [
                item for item in os.listdir(self.current_directory) 
                if item.startswith(text)
            ]
            completion_options = [
                cmd for cmd in available_commands if cmd.startswith(text)
            ] + filesystem_items
        except OSError:
            # Fallback to just commands if directory listing fails
            completion_options = [
                cmd for cmd in available_commands if cmd.startswith(text)
            ]
        
        if state < len(completion_options):
            return completion_options[state]
        else:
            return None
    
    def get_system_info(self):
        """
        Gather basic system information for display.
        
        Returns:
            dict: System information including platform, version, architecture,
                 processor, and Python version
        """
        return {
            'platform': platform.system(),
            'platform_version': platform.version(),
            'architecture': platform.architecture()[0],
            'processor': platform.processor(),
            'python_version': platform.python_version()
        }
    
    def display_welcome(self):
        """
        Display the welcome message with system information and available commands.
        
        Shows system details, available commands, and usage tips to help users
        get started with the terminal interface.
        """
        print("=" * DISPLAY_WIDTH)
        print("🐍 PYTHON COMMAND TERMINAL - CLI VERSION")
        print("=" * DISPLAY_WIDTH)
        print(f"System: {self.system_info['platform']} {self.system_info['platform_version']}")
        print(f"Python: {self.system_info['python_version']}")
        print(f"Architecture: {self.system_info['architecture']}")
        print()
        print("📋 Available Commands:")
        print("  pwd, cd, ls/dir, mkdir, rm/del, monitor, help, clear, history, exit")
        print()
        print("🤖 Natural Language Support:")
        print("  'create folder test', 'list files', 'show system info'")
        print("=" * DISPLAY_WIDTH)
        print()
    
    def get_current_directory(self):
        """
        Get the current working directory.
        
        Returns:
            str: The absolute path of the current working directory
        """
        return self.current_directory
    
    def change_directory(self, target_path):
        """
        Change the current working directory.
        
        Args:
            target_path (str): The target directory path (can be relative, absolute, 
                             ".." for parent, or "~" for home)
        
        Returns:
            str: Success or error message
        """
        try:
            if target_path == "..":
                new_path = os.path.dirname(self.current_directory)
            elif target_path == "~":
                new_path = os.path.expanduser("~")
            elif os.path.isabs(target_path):
                new_path = target_path
            else:
                new_path = os.path.join(self.current_directory, target_path)
            
            if os.path.exists(new_path) and os.path.isdir(new_path):
                self.current_directory = os.path.abspath(new_path)
                return f"✅ Changed directory to: {self.current_directory}"
            else:
                return f"❌ Error: Directory '{target_path}' not found"
        except Exception as e:
            return f"❌ Error changing directory: {str(e)}"
    
    def list_directory(self, target_path=None):
        """
        List the contents of a directory with detailed information.
        
        Args:
            target_path (str, optional): Directory path to list. If None, lists current directory
        
        Returns:
            str: Formatted directory listing or error message
        """
        try:
            directory_to_list = target_path if target_path else self.current_directory
            if not os.path.isabs(directory_to_list):
                directory_to_list = os.path.join(self.current_directory, directory_to_list)
            
            if not os.path.exists(directory_to_list):
                return f"❌ Error: Directory '{directory_to_list}' not found"
            
            directory_items = []
            for item_name in os.listdir(directory_to_list):
                item_full_path = os.path.join(directory_to_list, item_name)
                is_directory = os.path.isdir(item_full_path)
                file_size = os.path.getsize(item_full_path) if not is_directory else 0
                modification_time = datetime.fromtimestamp(
                    os.path.getmtime(item_full_path)
                ).strftime('%Y-%m-%d %H:%M')
                
                directory_items.append({
                    'name': item_name,
                    'type': 'directory' if is_directory else 'file',
                    'size': file_size,
                    'modified': modification_time
                })
            
            # Format output
            if not directory_items:
                return "📁 Directory is empty"
            
            output = f"\n📁 Contents of {directory_to_list}:\n"
            output += "─" * 80 + "\n"
            output += f"{'Name':<35} {'Type':<12} {'Size':<15} {'Modified':<18}\n"
            output += "─" * 80 + "\n"
            
            # Sort by type (directories first), then by name
            sorted_items = sorted(directory_items, key=lambda x: (x['type'], x['name'].lower()))
            for item in sorted_items:
                icon = "📁" if item['type'] == 'directory' else "📄"
                size_display = f"{item['size']:,} bytes" if item['type'] == 'file' else ""
                output += f"{icon} {item['name']:<32} {item['type']:<12} {size_display:<15} {item['modified']:<18}\n"
            
            return output
        except Exception as e:
            return f"❌ Error listing directory: {str(e)}"
    
    def create_directory(self, directory_name):
        """
        Create a new directory at the specified path.
        
        Args:
            directory_name (str): Name or path of the directory to create
        
        Returns:
            str: Success or error message
        """
        try:
            if not os.path.isabs(directory_name):
                directory_path = os.path.join(self.current_directory, directory_name)
            else:
                directory_path = directory_name
            
            os.makedirs(directory_path, exist_ok=True)
            return f"✅ Directory '{directory_path}' created successfully"
        except Exception as e:
            return f"❌ Error creating directory: {str(e)}"
    
    def remove_item(self, item_path):
        """
        Remove a file or directory from the filesystem.
        
        Args:
            item_path (str): Path to the file or directory to remove
        
        Returns:
            str: Success or error message
        """
        try:
            if not os.path.isabs(item_path):
                full_item_path = os.path.join(self.current_directory, item_path)
            else:
                full_item_path = item_path
            
            if not os.path.exists(full_item_path):
                return f"❌ Error: '{item_path}' not found"
            
            if os.path.isdir(full_item_path):
                os.rmdir(full_item_path)
                return f"✅ Directory '{item_path}' removed successfully"
            else:
                os.remove(full_item_path)
                return f"✅ File '{item_path}' removed successfully"
        except Exception as e:
            return f"❌ Error removing '{item_path}': {str(e)}"
    
    def get_system_monitoring(self):
        """
        Gather comprehensive system monitoring information.
        
        Collects CPU usage, memory statistics, disk usage, and top processes
        by CPU usage. Formats the information in a user-friendly display.
        
        Returns:
            str: Formatted system monitoring report or error message
        """
        try:
            # Get CPU usage with 1 second sampling interval for accuracy
            cpu_usage_percent = psutil.cpu_percent(interval=1)
            
            # Get memory information
            memory_stats = psutil.virtual_memory()
            
            # Get disk usage for the root drive
            root_drive = '/' if os.name != 'nt' else 'C:'
            disk_stats = psutil.disk_usage(root_drive)
            
            # Get top processes by CPU usage
            process_list = []
            for process in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
                try:
                    process_list.append(process.info)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    # Skip processes that no longer exist or we can't access
                    pass
            
            # Sort by CPU usage (descending) and get top processes
            top_processes = sorted(
                process_list, 
                key=lambda x: x['cpu_percent'] or 0, 
                reverse=True
            )[:TOP_PROCESSES_COUNT]
            
            # Format the monitoring output
            output = "\n🖥️  SYSTEM MONITORING\n"
            output += "=" * PROGRESS_BAR_WIDTH + "\n"
            
            # CPU Usage Display
            output += f"🔥 CPU Usage: {cpu_usage_percent:.1f}%\n"
            cpu_bar_filled = int(cpu_usage_percent / 2)  # Scale to 50 character width
            cpu_bar_empty = PROGRESS_BAR_WIDTH - cpu_bar_filled
            output += f"{'█' * cpu_bar_filled}{' ' * cpu_bar_empty}\n\n"
            
            # Memory Usage Display
            memory_total_gb = memory_stats.total / (1024**3)  # Convert bytes to GB
            memory_used_gb = memory_stats.used / (1024**3)
            memory_available_gb = memory_stats.available / (1024**3)
            
            output += f"💾 Memory Usage: {memory_stats.percent:.1f}%\n"
            output += f"   Total: {memory_total_gb:.1f} GB\n"
            output += f"   Used:  {memory_used_gb:.1f} GB\n"
            output += f"   Free:  {memory_available_gb:.1f} GB\n"
            memory_bar_filled = int(memory_stats.percent / 2)
            memory_bar_empty = PROGRESS_BAR_WIDTH - memory_bar_filled
            output += f"{'█' * memory_bar_filled}{' ' * memory_bar_empty}\n\n"
            
            # Disk Usage Display
            disk_total_gb = disk_stats.total / (1024**3)
            disk_used_gb = disk_stats.used / (1024**3)
            disk_free_gb = disk_stats.free / (1024**3)
            disk_usage_percent = (disk_stats.used / disk_stats.total) * 100
            
            output += f"💿 Disk Usage: {disk_usage_percent:.1f}%\n"
            output += f"   Total: {disk_total_gb:.1f} GB\n"
            output += f"   Used:  {disk_used_gb:.1f} GB\n"
            output += f"   Free:  {disk_free_gb:.1f} GB\n"
            disk_bar_filled = int(disk_usage_percent / 2)
            disk_bar_empty = PROGRESS_BAR_WIDTH - disk_bar_filled
            output += f"{'█' * disk_bar_filled}{' ' * disk_bar_empty}\n\n"
            
            # Top Processes Display
            output += "🚀 Top Processes (by CPU):\n"
            output += "-" * PROGRESS_BAR_WIDTH + "\n"
            for index, process in enumerate(top_processes, 1):
                process_name = (process['name'][:25] if process['name'] else 'Unknown')
                cpu_percent = process['cpu_percent'] or 0
                memory_percent = process['memory_percent'] or 0
                output += f"{index}. {process_name:<25} CPU: {cpu_percent:5.1f}% | MEM: {memory_percent:5.1f}%\n"
            
            return output
        except Exception as e:
            return f"❌ Error getting system information: {str(e)}"
    
    def execute_system_command(self, command_string):
        """
        Execute system commands safely with security restrictions.
        
        Args:
            command_string (str): The command to execute
            
        Returns:
            str: Command output or error message
        """
        try:
            # Security: Block potentially dangerous commands
            dangerous_command_patterns = ['rm -rf', 'format', 'del /f', 'shutdown', 'reboot']
            if any(dangerous_pattern in command_string.lower() for dangerous_pattern in dangerous_command_patterns):
                return "❌ Error: Command not allowed for security reasons"
            
            # Execute the command with timeout protection
            command_result = subprocess.run(
                command_string,
                shell=True,
                capture_output=True,
                text=True,
                cwd=self.current_directory,
                timeout=COMMAND_TIMEOUT_SECONDS
            )
            
            # Combine stdout and stderr for comprehensive output
            output = command_result.stdout
            if command_result.stderr:
                output += f"\n❌ Error: {command_result.stderr}"
            
            return output if output else "✅ Command executed successfully"
        except subprocess.TimeoutExpired:
            return f"❌ Error: Command timed out after {COMMAND_TIMEOUT_SECONDS} seconds"
        except Exception as e:
            return f"❌ Error executing command: {str(e)}"
    
    def parse_natural_language(self, user_input):
        """
        Parse natural language commands into system commands.
        
        Uses regular expressions to identify common command patterns
        in natural language and convert them to executable commands.
        
        Args:
            user_input (str): The natural language command from the user
            
        Returns:
            str or None: Translated command string, or None if no pattern matches
        """
        import re
        
        normalized_input = user_input.lower().strip()
        
        # Directory creation patterns
        # Matches: "create folder xyz", "make directory abc", "mkdir test"
        directory_creation_patterns = [
            r'create (?:folder|directory) (\w+)',
            r'make (?:folder|directory) (\w+)',
            r'mkdir (\w+)'
        ]
        
        # Directory listing patterns
        # Matches: "list files", "show contents", "ls"
        directory_listing_patterns = [
            r'list (?:files|directory|contents)',
            r'show (?:files|directory|contents)',
            r'ls'
        ]
        
        # Change directory patterns
        # Matches: "go to folder", "change to dir", "cd somewhere"
        directory_change_patterns = [
            r'(?:go to|change to|cd) (\w+)',
            r'enter (?:directory|folder) (\w+)'
        ]
        
        # System monitoring patterns
        # Matches: "show system info", "system monitor", "monitor"
        system_monitoring_patterns = [
            r'show system (?:info|information|monitor)',
            r'system (?:monitor|info)',
            r'monitor'
        ]
        
        # Check each pattern category
        for pattern in directory_creation_patterns:
            match = re.search(pattern, normalized_input)
            if match:
                return f"mkdir {match.group(1)}"
        
        for pattern in directory_listing_patterns:
            if re.search(pattern, normalized_input):
                return "ls"
        
        for pattern in directory_change_patterns:
            match = re.search(pattern, normalized_input)
            if match:
                return f"cd {match.group(1)}"
        
        for pattern in system_monitoring_patterns:
            if re.search(pattern, normalized_input):
                return "monitor"
        
        return None
    
    def execute_command(self, user_command):
        """
        Main command execution function that processes user input.
        
        Handles command history tracking, natural language processing,
        and routing to appropriate command handlers.
        
        Args:
            user_command (str): The command entered by the user
            
        Returns:
            str: Command result or error message
        """
        original_command = user_command
        user_command = user_command.strip()
        
        # Add command to history with timestamp
        command_history_entry = {
            'command': user_command,
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        self.command_history.append(command_history_entry)
        
        # Maintain history size limit
        if len(self.command_history) > MAX_COMMAND_HISTORY:
            self.command_history = self.command_history[-MAX_COMMAND_HISTORY:]
        
        if not user_command:
            return "❌ No command entered"
        
        # Try to parse natural language first
        parsed_command = self.parse_natural_language(user_command)
        if parsed_command:
            user_command = parsed_command
        
        # Split command into components
        command_parts = user_command.split()
        primary_command = command_parts[0].lower()
        
        # Handle built-in commands
        if primary_command == 'pwd':
            return f"📍 Current directory: {self.current_directory}"
        
        elif primary_command == 'cd':
            if len(command_parts) > 1:
                return self.change_directory(command_parts[1])
            else:
                # Default to home directory if no argument provided
                return self.change_directory(os.path.expanduser("~"))
        
        elif primary_command in ['ls', 'dir']:
            if len(command_parts) > 1:
                return self.list_directory(command_parts[1])
            else:
                return self.list_directory()
        
        elif primary_command == 'mkdir':
            if len(command_parts) > 1:
                return self.create_directory(command_parts[1])
            else:
                return "❌ Error: Please specify directory name"
        
        elif primary_command in ['rm', 'rmdir', 'del']:
            if len(command_parts) > 1:
                return self.remove_item(command_parts[1])
            else:
                return "❌ Error: Please specify file or directory name"
        
        elif primary_command in ['monitor', 'system']:
            return self.get_system_monitoring()
        
        elif primary_command == 'help':
            return self._get_help_text()
        
        elif primary_command == 'clear':
            # Clear screen and redisplay welcome message
            os.system('cls' if os.name == 'nt' else 'clear')
            self.display_welcome()
            return ""
        
        elif primary_command == 'history':
            return self._get_command_history()
        
        elif primary_command in ['exit', 'quit']:
            print("\n👋 Thank you for using Python Command Terminal!")
            print("Goodbye! 🐍")
            exit(0)
        
        else:
            # Try to execute as system command
            return self.execute_system_command(user_command)
    
    def _get_help_text(self):
        """
        Generate the help text for available commands.
        
        Returns:
            str: Formatted help documentation
        """
        return """
📋 AVAILABLE COMMANDS:
─────────────────────────────────────────────
📍 pwd                    - Show current directory
📁 cd <directory>         - Change directory
📄 ls/dir [directory]     - List directory contents
📁 mkdir <name>           - Create directory
🗑️  rm/del <name>          - Remove file or directory
🖥️  monitor/system        - Show system monitoring info
📋 help                   - Show this help message
🧹 clear                  - Clear terminal
📚 history                - Show command history
🚪 exit/quit              - Exit terminal

🤖 NATURAL LANGUAGE COMMANDS:
─────────────────────────────────────────────
• "create folder mydir"   - Creates a directory
• "list files"            - Lists current directory
• "go to documents"       - Changes to documents folder
• "show system info"      - Displays system monitoring

💡 TIPS:
─────────────────────────────────────────────
• Use Tab for auto-completion
• Use ↑/↓ arrows for command history
• Type 'exit' or 'quit' to close terminal
        """
    
    def _get_command_history(self):
        """
        Generate formatted command history display.
        
        Returns:
            str: Formatted command history or empty message
        """
        if not self.command_history:
            return "📚 No command history"
        
        output = "\n📚 COMMAND HISTORY:\n"
        output += "─" * PROGRESS_BAR_WIDTH + "\n"
        
        # Show last 10 commands
        recent_commands = self.command_history[-10:]
        for index, history_entry in enumerate(recent_commands, 1):
            output += f"{index:2d}. {history_entry['timestamp']} - {history_entry['command']}\n"
        
        return output
    
    def run(self):
        """
        Main terminal loop that handles user interaction.
        
        Continuously prompts for user input, processes commands, and displays results.
        Handles keyboard interrupts and EOF gracefully for clean exit.
        """
        try:
            while True:
                try:
                    # Create an informative prompt with current directory
                    abbreviated_directory = self.current_directory.replace(os.path.expanduser("~"), "~")
                    
                    # Truncate very long paths for readability
                    max_prompt_length = 40
                    if len(abbreviated_directory) > max_prompt_length:
                        abbreviated_directory = "..." + abbreviated_directory[-(max_prompt_length-3):]
                    
                    command_prompt = f"\n🐍 {abbreviated_directory} $ "
                    
                    # Get user input
                    user_input = input(command_prompt).strip()
                    
                    if user_input:
                        command_result = self.execute_command(user_input)
                        if command_result:
                            print(command_result)
                
                except KeyboardInterrupt:
                    # Handle Ctrl+C gracefully
                    print("\n\n👋 Exiting Python Command Terminal...")
                    print("Goodbye! 🐍")
                    break
                
                except EOFError:
                    # Handle Ctrl+D (EOF) gracefully
                    print("\n\n👋 Exiting Python Command Terminal...")
                    print("Goodbye! 🐍")
                    break
        
        except Exception as e:
            print(f"\n❌ Fatal error: {str(e)}")
            print("Terminal will now exit.")

def main():
    """
    Main function to start the CLI terminal application.
    
    Creates and runs a CLITerminal instance with error handling
    for initialization failures.
    """
    try:
        terminal_instance = CLITerminal()
        terminal_instance.run()
    except Exception as e:
        print(f"❌ Error starting terminal: {str(e)}")

if __name__ == "__main__":
    main()
