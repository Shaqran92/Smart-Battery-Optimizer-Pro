"""
System Properties Dialog - Shows comprehensive system information
Enhanced with Battery, Network, Storage, and Processes tabs
"""
import platform
import psutil
import socket
from datetime import datetime
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QGridLayout,
    QScrollArea, QWidget, QPushButton, QTabWidget, QProgressBar
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont

try:
    import GPUtil
    GPU_AVAILABLE = True
except Exception:
    GPU_AVAILABLE = False


class SystemPropertiesDialog(QDialog):
    """Dialog showing comprehensive system specifications"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("System Properties")
        self.setMinimumSize(700, 600)
        self.setModal(True)
        self.setStyleSheet("""
            QDialog {
                background-color: #0b1120;
            }
            QWidget {
                background-color: transparent;
                color: #ffffff;
            }
            QLabel {
                color: #ffffff;
                background: transparent;
            }
            QScrollArea {
                background: transparent;
                border: none;
            }
            QScrollBar:vertical {
                background: #0b1120;
                width: 10px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical {
                background: #00b4d8;
                min-height: 20px;
                border-radius: 5px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0;
            }
        """)
        self.cpu_name = "Detecting…"
        self.gpu_info = []
        self.process_rows = []
        self.pending = False
        self.init_ui()
        
        # Auto-refresh timer
        self.refresh_timer = QTimer()
        self.refresh_timer.timeout.connect(self.refresh_dynamic_data)
        self.refresh_timer.start(30000)
        self.refresh_dynamic_data()
    
    def init_ui(self):
        """Initialize the UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        
        # Title with refresh indicator
        title_layout = QHBoxLayout()
        title = QLabel("System Properties")
        title.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))
        title.setStyleSheet("color: #00b4d8;")
        title_layout.addWidget(title)
        
        self.refresh_label = QLabel("Live")
        self.refresh_label.setStyleSheet("color: #00b4d8; font-size: 11px;")
        title_layout.addStretch()
        title_layout.addWidget(self.refresh_label)
        layout.addLayout(title_layout)
        
        # Tab widget for organized info
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabWidget::pane { 
                border: 1px solid #1e293b; 
                border-radius: 8px; 
                background: #151e2d; 
            }
            QTabBar::tab { 
                padding: 10px 9px;
                margin-right: 4px; 
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                background: #0b1120;
                color: #94a3b8;
            }
            QTabBar::tab:selected { 
                background: #151e2d; 
                color: #00b4d8; 
                border-bottom: 2px solid #00b4d8;
            }
            QTabBar::tab:hover:!selected {
                color: #ffffff;
            }
        """)
        
        self.tabs.setUsesScrollButtons(True)
        self.tabs.setElideMode(Qt.TextElideMode.ElideRight)
        self.tabs.setAccessibleName("System details · Ctrl+Tab for next page")
        # All tabs
        self.tabs.addTab(self._create_system_tab(), "System")
        self.tabs.addTab(self._create_hardware_tab(), "Hardware")
        self.tabs.addTab(self._create_gpu_tab(), "GPU")
        self.tabs.addTab(self._create_battery_tab(), "Battery")
        self.tabs.addTab(self._create_network_tab(), "Network")
        self.tabs.addTab(self._create_storage_tab(), "Storage")
        self.tabs.addTab(self._create_processes_tab(), "Processes")
        
        layout.addWidget(self.tabs)
        
        # Button row
        btn_layout = QHBoxLayout()
        
        refresh_btn = QPushButton("Refresh")
        refresh_btn.setStyleSheet("""
            QPushButton {
                background: #00b4d8;
                color: #0b1120;
                border: none;
                padding: 10px 20px;
                border-radius: 6px;
                font-weight: bold;
            }
            QPushButton:hover { background: #00a0cc; }
        """)
        refresh_btn.clicked.connect(self.refresh_dynamic_data)
        btn_layout.addWidget(refresh_btn)
        
        btn_layout.addStretch()
        
        close_btn = QPushButton("Close")
        close_btn.setStyleSheet("""
            QPushButton {
                background: #151e2d;
                color: #ffffff;
                border: 1px solid #1e293b;
                padding: 10px 30px;
                border-radius: 6px;
                font-weight: bold;
            }
            QPushButton:hover { 
                background: #1e293b; 
                border-color: #00b4d8;
            }
        """)
        close_btn.clicked.connect(self.accept)
        btn_layout.addWidget(close_btn)
        
        layout.addLayout(btn_layout)
    
    def _create_info_card(self, icon: str, title: str, value: str) -> QFrame:
        """Create an info card widget"""
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background: #151e2d;
                border: 1px solid #1e293b;
                border-radius: 8px;
                padding: 10px;
            }
        """)
        layout = QHBoxLayout(card)
        layout.setContentsMargins(12, 8, 12, 8)
        
        icon_label = QLabel(icon)
        icon_label.setFont(QFont("Segoe UI Emoji", 18))
        icon_label.hide()
        
        text_layout = QVBoxLayout()
        text_layout.setSpacing(2)
        
        title_label = QLabel(title)
        title_label.setFont(QFont("Segoe UI", 9))
        title_label.setStyleSheet("color: #94a3b8; border: none; background: transparent;")
        text_layout.addWidget(title_label)
        
        value_label = QLabel(value)
        value_label.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        value_label.setStyleSheet("color: #ffffff; border: none; background: transparent;")
        value_label.setWordWrap(True)
        text_layout.addWidget(value_label)
        
        layout.addLayout(text_layout, 1)
        return card
    
    def _create_progress_card(self, icon: str, title: str, value: int, suffix: str = "%") -> QFrame:
        """Create an info card with progress bar"""
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background: #151e2d;
                border: 1px solid #1e293b;
                border-radius: 8px;
                padding: 10px;
            }
        """)
        layout = QHBoxLayout(card)
        layout.setContentsMargins(12, 8, 12, 8)
        
        icon_label = QLabel(icon)
        icon_label.setFont(QFont("Segoe UI Emoji", 18))
        icon_label.hide()
        
        content_layout = QVBoxLayout()
        content_layout.setSpacing(4)
        
        header_layout = QHBoxLayout()
        title_label = QLabel(title)
        title_label.setFont(QFont("Segoe UI", 9))
        title_label.setStyleSheet("color: #94a3b8; border: none; background: transparent;")
        header_layout.addWidget(title_label)
        
        value_label = QLabel(f"{value}{suffix}")
        value_label.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        value_label.setStyleSheet("color: #ffffff; border: none; background: transparent;")
        header_layout.addWidget(value_label)
        content_layout.addLayout(header_layout)
        
        progress = QProgressBar()
        progress.setValue(value)
        progress.setTextVisible(False)
        progress.setMaximumHeight(8)
        color = "#00b4d8" if value < 70 else "#FF9800" if value < 90 else "#F44336"
        progress.setStyleSheet(f"""
            QProgressBar {{ background: #0b1120; border-radius: 4px; }}
            QProgressBar::chunk {{ background: {color}; border-radius: 4px; }}
        """)
        content_layout.addWidget(progress)
        
        layout.addLayout(content_layout, 1)
        return card
    
    def _create_system_tab(self) -> QWidget:
        """Create system info tab"""
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(8)
        
        # OS Info
        os_info = f"{platform.system()} {platform.release()}"
        layout.addWidget(self._create_info_card("💻", "Operating System", os_info))
        layout.addWidget(self._create_info_card("📋", "Version", platform.version()))
        layout.addWidget(self._create_info_card("🔧", "Architecture", platform.machine()))
        layout.addWidget(self._create_info_card("🖥️", "Computer Name", platform.node()))
        layout.addWidget(self._create_info_card("👤", "Username", psutil.Process().username()))
        layout.addWidget(self._create_info_card("🐍", "Python Version", platform.python_version()))
        
        # Boot time
        boot_time = datetime.fromtimestamp(psutil.boot_time())
        layout.addWidget(self._create_info_card("⏱️", "System Boot Time", boot_time.strftime("%Y-%m-%d %H:%M:%S")))
        
        # Uptime
        uptime = datetime.now() - boot_time
        hours, remainder = divmod(int(uptime.total_seconds()), 3600)
        minutes, _ = divmod(remainder, 60)
        layout.addWidget(self._create_info_card("⏰", "Uptime", f"{hours}h {minutes}m"))
        
        layout.addStretch()
        scroll.setWidget(widget)
        return scroll
    
    def _create_hardware_tab(self) -> QWidget:
        """Create hardware info tab with detailed CPU information"""
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(8)
        
        # CPU - Get detailed info using WMI for actual name
        cpu_name = self.cpu_name
        layout.addWidget(self._create_info_card("⚡", "Processor", cpu_name))
        
        # Parse CPU to get type and generation
        cpu_type, cpu_gen = self._parse_cpu_info(cpu_name)
        if cpu_type:
            layout.addWidget(self._create_info_card("🏭", "Processor Type", cpu_type))
        if cpu_gen:
            layout.addWidget(self._create_info_card("📊", "Generation", cpu_gen))
        
        # CPU Architecture
        arch = platform.machine()
        arch_detail = "64-bit" if "64" in arch else "32-bit"
        layout.addWidget(self._create_info_card("🔧", "Architecture", f"{arch} ({arch_detail})"))
        
        cores = f"{psutil.cpu_count(logical=False)} Cores / {psutil.cpu_count(logical=True)} Threads"
        layout.addWidget(self._create_info_card("🔢", "CPU Cores", cores))
        
        # CPU Frequency
        try:
            freq = psutil.cpu_freq()
            if freq:
                max_freq = f" (Max: {freq.max:.0f} MHz)" if freq.max else ""
                layout.addWidget(self._create_info_card("📶", "CPU Frequency", f"{freq.current:.0f} MHz{max_freq}"))
        except:
            pass
        
        # CPU Usage with progress
        cpu_percent = int(psutil.cpu_percent(interval=None))
        layout.addWidget(self._create_progress_card("📊", "CPU Usage", cpu_percent))
        
        # RAM
        mem = psutil.virtual_memory()
        ram_total = f"{mem.total / (1024**3):.1f} GB"
        layout.addWidget(self._create_info_card("🧠", "Total RAM", ram_total))
        layout.addWidget(self._create_progress_card("📈", "RAM Usage", int(mem.percent)))
        
        layout.addStretch()
        scroll.setWidget(widget)
        return scroll
    
    def _get_cpu_name(self) -> str:
        """Get the actual CPU name using WMI or registry on Windows"""
        import sys
        
        if sys.platform == 'win32':
            # Try WMI first (most reliable)
            try:
                import subprocess
                result = subprocess.run(
                    ['wmic', 'cpu', 'get', 'name'],
                    capture_output=True, text=True, timeout=5,
                    creationflags=0x08000000  # CREATE_NO_WINDOW
                )
                # Parse output - skip header and empty lines
                for line in result.stdout.split('\n'):
                    line = line.strip()
                    if line and line.lower() != 'name':
                        return line
            except:
                pass
            
            # Fallback to registry
            try:
                import winreg
                key = winreg.OpenKey(
                    winreg.HKEY_LOCAL_MACHINE,
                    r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
                )
                cpu_name, _ = winreg.QueryValueEx(key, "ProcessorNameString")
                winreg.CloseKey(key)
                return cpu_name.strip()
            except:
                pass
        
        # Fallback to platform.processor()
        return platform.processor() or "Unknown CPU"
    
    def _parse_cpu_info(self, cpu_name: str) -> tuple:
        """Parse CPU name to extract type and generation"""
        import re
        cpu_type = None
        cpu_gen = None
        
        cpu_lower = cpu_name.lower()
        
        # Intel generation codenames
        intel_gens = {
            '14': '14th Gen (Meteor Lake)',
            '13': '13th Gen (Raptor Lake)',
            '12': '12th Gen (Alder Lake)',
            '11': '11th Gen (Tiger/Rocket Lake)',
            '10': '10th Gen (Comet/Ice Lake)',
            '9': '9th Gen (Coffee Lake)',
            '8': '8th Gen (Coffee/Kaby Lake)',
            '7': '7th Gen (Kaby Lake)',
            '6': '6th Gen (Skylake)',
            '5': '5th Gen (Broadwell)',
            '4': '4th Gen (Haswell)',
            '3': '3rd Gen (Ivy Bridge)',
            '2': '2nd Gen (Sandy Bridge)',
        }
        
        # Detect Intel processors
        if "intel" in cpu_lower:
            cpu_type = "Intel"
            
            # Extract i3/i5/i7/i9 type
            i_match = re.search(r'(i[3579])', cpu_lower)
            if i_match:
                i_series = i_match.group(1).upper()
                cpu_type = f"Intel Core {i_series}"
            
            if "core" in cpu_lower:
                # Method 1: Extract generation from descriptive text like "12th Gen"
                # This is the most reliable - CPU names often contain "Nth Gen"
                gen_text_match = re.search(r'(\d{1,2})(?:st|nd|rd|th)\s*gen', cpu_lower)
                if gen_text_match:
                    gen_num = gen_text_match.group(1)
                    if gen_num in intel_gens:
                        cpu_gen = intel_gens[gen_num]
                    else:
                        cpu_gen = f"{gen_num}th Generation"
                else:
                    # Method 2: Parse from model number as fallback
                    # 5-digit models (10th gen+): i7-10700 -> gen=10
                    match_5digit = re.search(r'i[3579]-(\d{2})(\d{3})', cpu_lower)
                    # 4-digit models (2nd-9th gen): i5-6200 -> gen=6
                    match_4digit = re.search(r'i[3579]-([2-9])(\d{3})', cpu_lower)
                    
                    if match_5digit:
                        gen_num = match_5digit.group(1)
                        if gen_num in intel_gens:
                            cpu_gen = intel_gens[gen_num]
                        else:
                            cpu_gen = f"{gen_num}th Generation"
                    elif match_4digit:
                        gen_num = match_4digit.group(1)
                        if gen_num in intel_gens:
                            cpu_gen = intel_gens[gen_num]
                        else:
                            cpu_gen = f"{gen_num}th Generation"
                    elif "ultra" in cpu_lower:
                        cpu_gen = "Intel Core Ultra (Latest)"
                        cpu_type = "Intel Core Ultra"
            elif "xeon" in cpu_lower:
                cpu_type = "Intel Xeon (Server/Workstation)"
            elif "pentium" in cpu_lower:
                cpu_type = "Intel Pentium"
            elif "celeron" in cpu_lower:
                cpu_type = "Intel Celeron"
        
        # Detect AMD processors
        elif "amd" in cpu_lower:
            cpu_type = "AMD"
            if "ryzen" in cpu_lower:
                # Extract Ryzen series (3, 5, 7, 9)
                match = re.search(r'ryzen\s*(\d)', cpu_lower)
                if match:
                    series = match.group(1)
                    cpu_type = f"AMD Ryzen {series}"
                
                # Extract generation from model (e.g., 7600 = 7000 series, 5600 = 5000 series)
                model_match = re.search(r'(\d)\d{3}', cpu_name)
                if model_match:
                    gen = model_match.group(1)
                    amd_gens = {
                        '7': 'Ryzen 7000 Series (Zen 4)',
                        '5': 'Ryzen 5000 Series (Zen 3)',
                        '3': 'Ryzen 3000 Series (Zen 2)',
                        '2': 'Ryzen 2000 Series (Zen+)',
                        '1': 'Ryzen 1000 Series (Zen)',
                    }
                    cpu_gen = amd_gens.get(gen, f"Ryzen {gen}000 Series")
            elif "threadripper" in cpu_lower:
                cpu_type = "AMD Threadripper (HEDT)"
            elif "epyc" in cpu_lower:
                cpu_type = "AMD EPYC (Server)"
        
        # Detect Apple Silicon
        elif "apple" in cpu_lower or "m1" in cpu_lower or "m2" in cpu_lower or "m3" in cpu_lower:
            cpu_type = "Apple Silicon"
            if "m3" in cpu_lower:
                cpu_gen = "M3 Series (3nm)"
            elif "m2" in cpu_lower:
                cpu_gen = "M2 Series (5nm)"
            elif "m1" in cpu_lower:
                cpu_gen = "M1 Series (5nm)"
        
        # Detect Qualcomm
        elif "qualcomm" in cpu_lower or "snapdragon" in cpu_lower:
            cpu_type = "Qualcomm Snapdragon"
            if "x" in cpu_lower:
                cpu_gen = "Snapdragon X Series (ARM)"
        
        return cpu_type, cpu_gen
    
    def _get_all_gpus(self) -> list:
        """Get all GPUs including integrated via WMI on Windows"""
        import sys
        gpus = []
        self.gpu_status = "No video adapters reported"
        
        if sys.platform == 'win32':
            try:
                import subprocess
                # Get GPU name, adapter RAM, driver version, video processor
                result = subprocess.run(
                    ['wmic', 'path', 'win32_videocontroller', 'get',
                     'Name,AdapterRAM,DriverVersion,VideoProcessor,AdapterDACType,Status,CurrentRefreshRate',
                     '/format:csv'],
                    capture_output=True, text=True, timeout=10,
                    creationflags=0x08000000  # CREATE_NO_WINDOW
                )
                result.check_returncode()
                lines = [l.strip() for l in result.stdout.strip().split('\n') if l.strip()]
                if len(lines) > 1:
                    headers = [h.strip() for h in lines[0].split(',')]
                    for line in lines[1:]:
                        values = [v.strip() for v in line.split(',')]
                        if len(values) >= len(headers):
                            gpu_info = dict(zip(headers, values))
                            name = gpu_info.get('Name', '')
                            if name:
                                # Determine if integrated or dedicated
                                name_lower = name.lower()
                                is_integrated = any(kw in name_lower for kw in [
                                    'intel', 'uhd', 'hd graphics', 'iris', 'integrated'
                                ]) and not any(kw in name_lower for kw in ['arc', 'a770', 'a750', 'a380'])
                                
                                vram_bytes = gpu_info.get('AdapterRAM', '0')
                                try:
                                    vram_mb = int(vram_bytes) / (1024 * 1024)
                                except:
                                    vram_mb = 0
                                
                                gpus.append({
                                    'name': name,
                                    'driver': gpu_info.get('DriverVersion', 'N/A'),
                                    'vram_mb': vram_mb,
                                    'status': gpu_info.get('Status', 'N/A'),
                                    'refresh_rate': gpu_info.get('CurrentRefreshRate', 'N/A'),
                                    'is_integrated': is_integrated,
                                    'type': 'Integrated' if is_integrated else 'Dedicated'
                                })
            except PermissionError:
                self.gpu_status = "Permission denied reading GPU"
            except Exception:
                self.gpu_status = "GPU query failed or WMIC is unavailable"
        
        # Also try GPUtil for dedicated GPU live stats
        if GPU_AVAILABLE:
            try:
                gpu_list = GPUtil.getGPUs()
                for gpu_util in gpu_list:
                    # Try to match with WMI results
                    matched = False
                    for g in gpus:
                        if gpu_util.name.lower() in g['name'].lower() or g['name'].lower() in gpu_util.name.lower():
                            g['load'] = gpu_util.load * 100
                            g['mem_used'] = gpu_util.memoryUsed
                            g['mem_total'] = gpu_util.memoryTotal
                            g['temperature'] = gpu_util.temperature
                            matched = True
                            break
                    if not matched:
                        gpus.append({
                            'name': gpu_util.name,
                            'driver': gpu_util.driver,
                            'vram_mb': gpu_util.memoryTotal,
                            'status': 'OK',
                            'is_integrated': False,
                            'type': 'Dedicated',
                            'load': gpu_util.load * 100,
                            'mem_used': gpu_util.memoryUsed,
                            'mem_total': gpu_util.memoryTotal,
                            'temperature': gpu_util.temperature,
                        })
            except:
                pass
        
        return gpus
    
    def _create_gpu_tab(self) -> QWidget:
        """Create GPU info tab with both dedicated and integrated GPU detection"""
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(8)
        
        gpus = self.gpu_info
        
        if gpus:
            # Separate dedicated and integrated
            dedicated = [g for g in gpus if not g.get('is_integrated', False)]
            integrated = [g for g in gpus if g.get('is_integrated', False)]
            
            # Dedicated GPUs section
            if dedicated:
                section_label = QLabel("Dedicated Graphics")
                section_label.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
                section_label.setStyleSheet("color: #00b4d8; background: transparent;")
                layout.addWidget(section_label)
                
                for i, gpu in enumerate(dedicated):
                    layout.addWidget(self._create_info_card("🎮", f"GPU {i+1}", gpu['name']))
                    layout.addWidget(self._create_info_card("📋", "Type", "Dedicated Graphics"))
                    
                    if 'load' in gpu:
                        layout.addWidget(self._create_progress_card("📊", "GPU Load", int(gpu['load'])))
                    if 'mem_used' in gpu and 'mem_total' in gpu:
                        mem_pct = int((gpu['mem_used'] / gpu['mem_total']) * 100) if gpu['mem_total'] > 0 else 0
                        layout.addWidget(self._create_progress_card("🧠", "VRAM Usage", mem_pct))
                        layout.addWidget(self._create_info_card("💾", "VRAM",
                            f"{gpu['mem_used']:.0f} MB / {gpu['mem_total']:.0f} MB"))
                    elif gpu.get('vram_mb', 0) > 0:
                        layout.addWidget(self._create_info_card("💾", "VRAM", f"{gpu['vram_mb']:.0f} MB"))
                    
                    if 'temperature' in gpu and gpu['temperature']:
                        temp = gpu['temperature']
                        temp_color = "🟢" if temp < 60 else "🟡" if temp < 80 else "🔴"
                        layout.addWidget(self._create_info_card("🌡️", "Temperature", f"{temp_color} {temp}°C"))
                    
                    layout.addWidget(self._create_info_card("🔧", "Driver", gpu.get('driver', 'N/A')))
                    layout.addWidget(self._create_info_card("✅", "Status", gpu.get('status', 'N/A')))
                    
                    if gpu.get('refresh_rate', 'N/A') != 'N/A':
                        layout.addWidget(self._create_info_card("🖥️", "Refresh Rate", f"{gpu['refresh_rate']} Hz"))
            
            # Separator
            if dedicated and integrated:
                sep = QFrame()
                sep.setFrameShape(QFrame.Shape.HLine)
                sep.setStyleSheet("background-color: #1e293b; max-height: 1px; margin: 8px 0;")
                layout.addWidget(sep)
            
            # Integrated GPUs section
            if integrated:
                section_label = QLabel("Integrated Graphics")
                section_label.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
                section_label.setStyleSheet("color: #4fc3f7; background: transparent;")
                layout.addWidget(section_label)
                
                for i, gpu in enumerate(integrated):
                    layout.addWidget(self._create_info_card("🔷", f"iGPU {i+1}", gpu['name']))
                    layout.addWidget(self._create_info_card("📋", "Type", "Integrated Graphics"))
                    
                    if gpu.get('vram_mb', 0) > 0:
                        vram = gpu['vram_mb']
                        if vram >= 1024:
                            layout.addWidget(self._create_info_card("💾", "Shared Memory", f"{vram/1024:.1f} GB"))
                        else:
                            layout.addWidget(self._create_info_card("💾", "Shared Memory", f"{vram:.0f} MB"))
                    
                    layout.addWidget(self._create_info_card("🔧", "Driver", gpu.get('driver', 'N/A')))
                    layout.addWidget(self._create_info_card("✅", "Status", gpu.get('status', 'N/A')))
            
            if not dedicated and not integrated:
                layout.addWidget(self._create_info_card("ℹ️", "GPU", getattr(self, "gpu_status", "Querying GPU…")))
        else:
            layout.addWidget(self._create_info_card("ℹ️", "GPU", getattr(self, "gpu_status", "Querying GPU…")))
        
        layout.addStretch()
        scroll.setWidget(widget)
        return scroll
    
    def _create_battery_tab(self) -> QWidget:
        """Create battery info tab"""
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(8)
        
        battery = psutil.sensors_battery()
        if battery:
            # Battery percentage
            layout.addWidget(self._create_progress_card("🔋", "Battery Level", int(battery.percent)))
            
            # Charging status
            status = "AC connected" if battery.power_plugged else "On Battery"
            layout.addWidget(self._create_info_card("🔌", "Power Status", status))
            
            # Time remaining
            if not battery.power_plugged and battery.secsleft > 0 and battery.secsleft != psutil.POWER_TIME_UNLIMITED:
                hours, remainder = divmod(battery.secsleft, 3600)
                minutes, _ = divmod(remainder, 60)
                time_str = f"{int(hours)}h {int(minutes)}m remaining"
            elif battery.power_plugged:
                time_str = "Unavailable on AC"
            else:
                time_str = "Calculating..."
            layout.addWidget(self._create_info_card("⏱️", "Time Remaining", time_str))
            
            # Power mode indicator
            if battery.power_plugged:
                mode = "AC Power"
            elif battery.percent > 50:
                mode = "Normal"
            elif battery.percent > 20:
                mode = "Power Saver Recommended"
            else:
                mode = "Low Battery - Charge Now!"
            layout.addWidget(self._create_info_card("💡", "Power Mode", mode))
        else:
            layout.addWidget(self._create_info_card("🖥️", "Battery", "No battery detected (Desktop PC)"))
        
        layout.addStretch()
        scroll.setWidget(widget)
        return scroll
    
    def _create_network_tab(self) -> QWidget:
        """Create network info tab"""
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(8)
        
        # Hostname
        layout.addWidget(self._create_info_card("🖥️", "Hostname", socket.gethostname()))
        
        # IP Address
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
            s.close()
            layout.addWidget(self._create_info_card("🌐", "Local IP Address", local_ip))
        except:
            layout.addWidget(self._create_info_card("🌐", "Local IP Address", "N/A"))
        
        # Network interfaces
        net_if = psutil.net_if_addrs()
        for name, addrs in net_if.items():
            if name.startswith(('Ethernet', 'Wi-Fi', 'eth', 'wlan', 'en')):
                for addr in addrs:
                    if addr.family == socket.AF_INET:
                        layout.addWidget(self._create_info_card("📡", name, addr.address))
                        break
        
        # Network IO
        net_io = psutil.net_io_counters()
        sent_gb = net_io.bytes_sent / (1024**3)
        recv_gb = net_io.bytes_recv / (1024**3)
        layout.addWidget(self._create_info_card("📤", "Data Sent (Session)", f"{sent_gb:.2f} GB"))
        layout.addWidget(self._create_info_card("📥", "Data Received (Session)", f"{recv_gb:.2f} GB"))
        
        layout.addStretch()
        scroll.setWidget(widget)
        return scroll
    
    def _create_storage_tab(self) -> QWidget:
        """Create storage info tab"""
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(8)
        
        # All partitions
        partitions = psutil.disk_partitions()
        for partition in partitions:
            try:
                usage = psutil.disk_usage(partition.mountpoint)
                total_gb = usage.total / (1024**3)
                free_gb = usage.free / (1024**3)
                used_percent = int(usage.percent)
                
                layout.addWidget(self._create_info_card("💾", f"Drive {partition.device}", 
                    f"{partition.fstype} - {total_gb:.0f} GB total"))
                layout.addWidget(self._create_progress_card("📊", f"Usage ({free_gb:.0f} GB free)", used_percent))
            except:
                continue
        
        # Disk IO
        try:
            disk_io = psutil.disk_io_counters()
            read_gb = disk_io.read_bytes / (1024**3)
            write_gb = disk_io.write_bytes / (1024**3)
            layout.addWidget(self._create_info_card("📖", "Disk Read (Session)", f"{read_gb:.2f} GB"))
            layout.addWidget(self._create_info_card("✏️", "Disk Write (Session)", f"{write_gb:.2f} GB"))
        except:
            pass
        
        layout.addStretch()
        scroll.setWidget(widget)
        return scroll
    
    def _create_processes_tab(self) -> QWidget:
        """Create processes info tab"""
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(8)
        
        # Process count
        process_count = len(psutil.pids())
        layout.addWidget(self._create_info_card("📊", "Total Processes", str(process_count)))
        
        # Top 5 CPU processes
        processes = self.process_rows
        if not processes:
            layout.addWidget(QLabel("Waiting for active processes…"))
        # Sort by CPU
        top_cpu = sorted(processes, key=lambda x: x.get('cpu_percent', 0), reverse=True)[:5]
        layout.addWidget(QLabel("Top CPU Processes (% of machine)"))
        for p in top_cpu:
            if p.get('cpu_percent', 0) > 0:
                layout.addWidget(self._create_info_card("⚡", p.get('name', 'Unknown')[:25], 
                    f"CPU: {p.get('cpu_percent', 0):.1f}%"))
        
        # Sort by Memory
        top_mem = sorted(processes, key=lambda x: x.get('memory_percent', 0), reverse=True)[:5]
        layout.addWidget(QLabel("Top Memory Processes"))
        for p in top_mem:
            if p.get('memory_percent', 0) > 0:
                layout.addWidget(self._create_info_card("📈", p.get('name', 'Unknown')[:25], 
                    f"RAM: {p.get('memory_percent', 0):.1f}%"))
        
        layout.addStretch()
        scroll.setWidget(widget)
        return scroll
    
    def refresh_dynamic_data(self):
        if self.pending:
            return
        from utils.thread_pool import thread_pool
        self.pending = True
        self.refresh_label.setText("Updating…")
        def collect():
            from cpu_sampling import shared_sample as sample
            total, rows = sample(include_inactive=True)
            memory = psutil.virtual_memory().total
            for row in rows:
                row["memory_percent"] = (row["memory_mb"] or 0) * 1048576 * 100 / memory
            return self._get_cpu_name(), self._get_all_gpus(), rows

        thread_pool.run_async(collect, on_error=lambda error: self.refresh_label.setText("Stale · refresh failed · retry"),
                              on_result=self.apply_hardware, on_complete=lambda: setattr(self, "pending", False))

    def apply_hardware(self, values):
        self.cpu_name, self.gpu_info, self.process_rows = values
        self.refresh_all_tabs()
        self.refresh_label.setText("Updated · Ctrl+Tab for next page")

    def refresh_all_tabs(self):
        """Refresh all tabs (manual refresh)"""
        current_index = self.tabs.currentIndex()
        
        # Recreate tabs with fresh data
        while self.tabs.count():
            page = self.tabs.widget(0)
            self.tabs.removeTab(0)
            page.deleteLater()
        self.tabs.addTab(self._create_system_tab(), "System")
        self.tabs.addTab(self._create_hardware_tab(), "Hardware")
        self.tabs.addTab(self._create_gpu_tab(), "GPU")
        self.tabs.addTab(self._create_battery_tab(), "Battery")
        self.tabs.addTab(self._create_network_tab(), "Network")
        self.tabs.addTab(self._create_storage_tab(), "Storage")
        self.tabs.addTab(self._create_processes_tab(), "Processes")
        
        self.tabs.setCurrentIndex(current_index)
    
    def closeEvent(self, event):
        """Stop timer on close"""
        self.refresh_timer.stop()
        super().closeEvent(event)
