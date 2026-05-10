"""
PDF Report Generation Module
Generates comprehensive battery health reports in PDF format
"""
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional, List
import os

logger = logging.getLogger(__name__)

# Try to import fpdf, fall back gracefully
try:
    from fpdf import FPDF
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False
    logger.warning("fpdf2 not installed, PDF reports unavailable. Install with: pip install fpdf2")


class BatteryReport:
    """Generates PDF battery health reports"""
    
    def __init__(self):
        self.pdf = None
        self.report_dir = Path.home() / ".battery_optimizer" / "reports"
        self.report_dir.mkdir(parents=True, exist_ok=True)
        
    def is_available(self) -> bool:
        """Check if PDF generation is available"""
        return PDF_AVAILABLE
        
    def generate(self, data: Dict[str, Any], filename: Optional[str] = None) -> Optional[Path]:
        """
        Generate a PDF report from battery data.
        
        Args:
            data: Dictionary containing battery metrics and history
            filename: Optional custom filename (auto-generated if None)
            
        Returns:
            Path to generated PDF, or None if generation failed
        """
        if not PDF_AVAILABLE:
            logger.error("PDF generation not available")
            return None
            
        try:
            self.pdf = FPDF()
            self.pdf.set_auto_page_break(auto=True, margin=15)
            
            # Add cover page
            self._add_cover_page(data)
            
            # Add summary page
            self._add_summary_page(data)
            
            # Add health metrics page
            self._add_health_page(data)
            
            # Add recommendations page
            self._add_recommendations_page(data)
            
            # Generate filename
            if filename is None:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"battery_report_{timestamp}.pdf"
            
            output_path = self.report_dir / filename
            self.pdf.output(str(output_path))
            
            logger.info(f"Report generated: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Failed to generate report: {e}")
            return None
    
    def _add_cover_page(self, data: Dict[str, Any]):
        """Add cover page to report"""
        self.pdf.add_page()
        
        # Title
        self.pdf.set_font("Helvetica", "B", 28)
        self.pdf.set_text_color(0, 102, 204)
        self.pdf.cell(0, 60, "", ln=True)
        self.pdf.cell(0, 20, "Battery Health Report", align="C", ln=True)
        
        # Subtitle
        self.pdf.set_font("Helvetica", "", 14)
        self.pdf.set_text_color(100, 100, 100)
        self.pdf.cell(0, 10, "Smart Battery Optimizer", align="C", ln=True)
        
        # Date
        self.pdf.cell(0, 30, "", ln=True)
        self.pdf.set_font("Helvetica", "", 12)
        self.pdf.cell(0, 10, f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", align="C", ln=True)
        
        # Current status
        battery_percent = data.get("current_percent", "N/A")
        health_percent = data.get("health_percent", "N/A")
        
        self.pdf.cell(0, 40, "", ln=True)
        self.pdf.set_font("Helvetica", "B", 18)
        self.pdf.set_text_color(0, 0, 0)
        self.pdf.cell(0, 10, f"Current Battery: {battery_percent}%", align="C", ln=True)
        self.pdf.cell(0, 10, f"Battery Health: {health_percent}%", align="C", ln=True)
    
    def _add_summary_page(self, data: Dict[str, Any]):
        """Add summary statistics page"""
        self.pdf.add_page()
        
        # Header
        self._add_section_header("Summary Statistics")
        
        # Summary table
        stats = [
            ("Battery Level", f"{data.get('current_percent', 'N/A')}%"),
            ("Health Score", f"{data.get('health_percent', 'N/A')}%"),
            ("Cycle Count", str(data.get('cycle_count', 'N/A'))),
            ("Design Capacity", f"{data.get('design_capacity', 'N/A')} mWh"),
            ("Current Capacity", f"{data.get('current_capacity', 'N/A')} mWh"),
            ("Power State", "Charging" if data.get('is_charging') else "Discharging"),
            ("Discharge Rate", f"{data.get('discharge_rate', 'N/A')} W"),
            ("Time Remaining", data.get('time_remaining', 'N/A')),
        ]
        
        self._add_table(stats)
        
        # Energy score if available
        if 'energy_score' in data:
            self.pdf.cell(0, 15, "", ln=True)
            self._add_section_header("Energy Efficiency Score")
            score = data['energy_score']
            self.pdf.set_font("Helvetica", "B", 36)
            self.pdf.set_text_color(0, 150, 0) if score.get('total_score', 0) >= 70 else self.pdf.set_text_color(200, 100, 0)
            self.pdf.cell(0, 20, f"{score.get('total_score', 'N/A')} / 100", align="C", ln=True)
            self.pdf.set_font("Helvetica", "", 14)
            self.pdf.set_text_color(0, 0, 0)
            self.pdf.cell(0, 10, f"Grade: {score.get('grade', 'N/A')}", align="C", ln=True)
    
    def _add_health_page(self, data: Dict[str, Any]):
        """Add detailed health metrics page"""
        self.pdf.add_page()
        
        self._add_section_header("Health Analysis")
        
        # Health breakdown
        self.pdf.set_font("Helvetica", "", 11)
        self.pdf.set_text_color(60, 60, 60)
        
        health = data.get('health_percent', 100)
        if health >= 80:
            status = "Good - Your battery is in healthy condition"
            self.pdf.set_text_color(0, 128, 0)
        elif health >= 60:
            status = "Fair - Some wear detected, monitor regularly"
            self.pdf.set_text_color(200, 150, 0)
        else:
            status = "Poor - Battery replacement recommended"
            self.pdf.set_text_color(200, 0, 0)
            
        self.pdf.multi_cell(0, 8, status)
        self.pdf.set_text_color(0, 0, 0)
        
        # Wear analysis
        self.pdf.cell(0, 10, "", ln=True)
        self.pdf.set_font("Helvetica", "B", 12)
        self.pdf.cell(0, 8, "Wear Analysis:", ln=True)
        self.pdf.set_font("Helvetica", "", 11)
        
        design_cap = data.get('design_capacity', 0)
        current_cap = data.get('current_capacity', 0)
        if design_cap and current_cap:
            wear = ((design_cap - current_cap) / design_cap) * 100
            self.pdf.cell(0, 8, f"Capacity lost: {wear:.1f}%", ln=True)
            
        cycles = data.get('cycle_count', 0)
        if cycles:
            self.pdf.cell(0, 8, f"Charge cycles: {cycles}", ln=True)
            if cycles < 300:
                self.pdf.cell(0, 8, "  -> Low cycle count, battery is relatively new", ln=True)
            elif cycles < 500:
                self.pdf.cell(0, 8, "  -> Moderate use, good condition expected", ln=True)
            else:
                self.pdf.cell(0, 8, "  -> High cycle count, increased wear expected", ln=True)
    
    def _add_recommendations_page(self, data: Dict[str, Any]):
        """Add recommendations page"""
        self.pdf.add_page()
        
        self._add_section_header("Recommendations")
        
        recommendations = data.get('recommendations', [])
        if not recommendations:
            recommendations = [
                "Keep battery between 20-80% for optimal longevity",
                "Avoid extreme temperatures",
                "Unplug when fully charged",
                "Run calibration every 2-3 months"
            ]
        
        self.pdf.set_font("Helvetica", "", 11)
        for i, rec in enumerate(recommendations, 1):
            # Clean emoji if present
            rec_text = rec.encode('ascii', 'ignore').decode('ascii').strip()
            if rec_text:
                self.pdf.multi_cell(0, 8, f"{i}. {rec_text}")
                self.pdf.cell(0, 3, "", ln=True)
        
        # Footer
        self.pdf.cell(0, 20, "", ln=True)
        self.pdf.set_font("Helvetica", "I", 9)
        self.pdf.set_text_color(128, 128, 128)
        self.pdf.multi_cell(0, 6, 
            "This report was generated by Smart Battery Optimizer. "
            "For the most accurate results, run this report when unplugged and at medium battery level."
        )
    
    def _add_section_header(self, title: str):
        """Add a section header"""
        self.pdf.set_font("Helvetica", "B", 16)
        self.pdf.set_text_color(0, 80, 160)
        self.pdf.cell(0, 15, title, ln=True)
        self.pdf.set_draw_color(0, 80, 160)
        self.pdf.line(10, self.pdf.get_y(), 200, self.pdf.get_y())
        self.pdf.cell(0, 5, "", ln=True)
        self.pdf.set_text_color(0, 0, 0)
    
    def _add_table(self, data: List[tuple]):
        """Add a simple two-column table"""
        self.pdf.set_font("Helvetica", "", 11)
        
        for label, value in data:
            self.pdf.set_font("Helvetica", "B", 11)
            self.pdf.cell(80, 8, label, border=0)
            self.pdf.set_font("Helvetica", "", 11)
            self.pdf.cell(0, 8, str(value), border=0, ln=True)


# Singleton instance
report_generator = BatteryReport()
