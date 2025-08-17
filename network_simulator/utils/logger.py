"""
Logging system for network simulation devices and events
"""

import logging
import os
import time
from datetime import datetime
from typing import Dict, Any
from colorama import Fore, Style, init

# Initialize colorama for cross-platform colored output
init(autoreset=True)

class Logger:
    """Centralized logging system for network simulation"""
    
    def __init__(self, device_id: str, log_dir: str = "logs"):
        self.device_id = device_id
        self.log_dir = log_dir
        self.setup_logging()
        
    def setup_logging(self):
        """Setup file and console logging"""
        # Create log directory if it doesn't exist
        os.makedirs(self.log_dir, exist_ok=True)
        
        # Create logger
        self.logger = logging.getLogger(self.device_id)
        self.logger.setLevel(logging.DEBUG)
        
        # Prevent duplicate handlers
        if not self.logger.handlers:
            # File handler
            file_handler = logging.FileHandler(
                os.path.join(self.log_dir, f"{self.device_id}.log")
            )
            file_handler.setLevel(logging.DEBUG)
            
            # Console handler
            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.INFO)
            
            # Formatter
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            file_handler.setFormatter(formatter)
            console_handler.setFormatter(formatter)
            
            # Add handlers
            self.logger.addHandler(file_handler)
            self.logger.addHandler(console_handler)
    
    def info(self, message: str):
        """Log info message with color"""
        colored_msg = f"{Fore.GREEN}[INFO]{Style.RESET_ALL} {message}"
        self.logger.info(message)
        print(f"{self.device_id}: {colored_msg}")
    
    def warning(self, message: str):
        """Log warning message with color"""
        colored_msg = f"{Fore.YELLOW}[WARN]{Style.RESET_ALL} {message}"
        self.logger.warning(message)
        print(f"{self.device_id}: {colored_msg}")
    
    def error(self, message: str):
        """Log error message with color"""
        colored_msg = f"{Fore.RED}[ERROR]{Style.RESET_ALL} {message}"
        self.logger.error(message)
        print(f"{self.device_id}: {colored_msg}")
    
    def debug(self, message: str):
        """Log debug message"""
        self.logger.debug(message)
    
    def packet_sent(self, packet_type: str, destination: str, details: str = ""):
        """Log packet sent event"""
        msg = f"PACKET_SENT: {packet_type} -> {destination}"
        if details:
            msg += f" ({details})"
        self.info(msg)
    
    def packet_received(self, packet_type: str, source: str, details: str = ""):
        """Log packet received event"""
        msg = f"PACKET_RECEIVED: {packet_type} from {source}"
        if details:
            msg += f" ({details})"
        self.info(msg)
    
    def packet_dropped(self, packet_type: str, reason: str):
        """Log packet dropped event"""
        msg = f"PACKET_DROPPED: {packet_type} - {reason}"
        self.warning(msg)
    
    def link_status(self, link_id: str, status: str):
        """Log link status change"""
        msg = f"LINK_STATUS: {link_id} -> {status}"
        self.info(msg)
    
    def routing_update(self, table: str, changes: str):
        """Log routing table updates"""
        msg = f"ROUTING_UPDATE: {table} - {changes}"
        self.info(msg)
