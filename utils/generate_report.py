from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from datetime import datetime
import matplotlib.pyplot as plt
import io
from reportlab.platypus import Image

class FacialRecognitionReport:
    def __init__(self):
        # System Information
        self.system_name = "Face Recognition System"
        self.version = "2.1.0"
        self.model_type = "ArcFace and BlazeFace "
        self.dataset = "Custom Dataset (1240)"
        
        # Performance Metrics
        self.training_accuracy = 98.5
        self.validation_accuracy = 96.8
        self.test_accuracy = 95.2
        self.precision = 97.9
        self.recall = 97.3
        self.f1_score = 97.6
        
        # Speed Metrics
        self.avg_response_time = 145  # ms
        self.max_response_time = 280  # ms
        self.min_response_time = 95   # ms
        self.throughput = 45  # faces/second
        
        # Error Analysis
        self.false_positive_rate = 2.1
        self.false_negative_rate = 2.7
        self.detection_rate = 99.1
        self.total_faces = 1250
        
    def create_performance_chart(self):
        """Create a performance metrics bar chart"""
        fig, ax = plt.subplots(figsize=(8, 4))
        
        metrics = ['Training\nAccuracy', 'Validation\nAccuracy', 'Test\nAccuracy', 'Precision', 'Recall', 'F1-Score']
        values = [self.training_accuracy, self.validation_accuracy, self.test_accuracy, 
                  self.precision, self.recall, self.f1_score]
        
        bars = ax.bar(metrics, values, color=['#3b82f6', '#60a5fa', '#93c5fd', '#34d399', '#10b981', '#059669'])
        ax.set_ylabel('Percentage (%)', fontsize=10)
        ax.set_title('Model Performance Metrics', fontsize=12, fontweight='bold')
        ax.set_ylim(90, 100)
        ax.grid(axis='y', alpha=0.3)
        
        # Add value labels on bars
        for bar in bars:
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height,
                    f'{height:.1f}%',
                    ha='center', va='bottom', fontsize=9)
        
        plt.tight_layout()
        
        # Save to bytes
        img_buffer = io.BytesIO()
        plt.savefig(img_buffer, format='png', dpi=150, bbox_inches='tight')
        img_buffer.seek(0)
        plt.close()
        
        return img_buffer
    
    def create_speed_chart(self):
        """Create a speed analysis chart"""
        fig, ax = plt.subplots(figsize=(8, 4))
        
        metrics = ['Min\nResponse', 'Avg\nResponse', 'Max\nResponse']
        values = [self.min_response_time, self.avg_response_time, self.max_response_time]
        
        bars = ax.bar(metrics, values, color=['#10b981', '#f59e0b', '#ef4444'])
        ax.set_ylabel('Time (ms)', fontsize=10)
        ax.set_title('Response Time Analysis', fontsize=12, fontweight='bold')
        ax.grid(axis='y', alpha=0.3)
        
        # Add value labels on bars
        for bar in bars:
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height,
                    f'{int(height)}ms',
                    ha='center', va='bottom', fontsize=9)
        
        plt.tight_layout()
        
        # Save to bytes
        img_buffer = io.BytesIO()
        plt.savefig(img_buffer, format='png', dpi=150, bbox_inches='tight')
        img_buffer.seek(0)
        plt.close()
        
        return img_buffer
    
    def generate_report(self, filename="Facial_Recognition_System_Report.pdf"):
        """Generate the complete PDF report"""
        doc = SimpleDocTemplate(filename, pagesize=letter,
                                rightMargin=72, leftMargin=72,
                                topMargin=72, bottomMargin=18)
        
        # Container for PDF elements
        story = []
        styles = getSampleStyleSheet()
        
        # Custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1e3a8a'),
            spaceAfter=12,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        )
        
        subtitle_style = ParagraphStyle(
            'CustomSubtitle',
            parent=styles['Heading2'],
            fontSize=16,
            textColor=colors.HexColor('#3b82f6'),
            spaceAfter=10,
            alignment=TA_CENTER
        )
        
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=14,
            textColor=colors.HexColor('#1e40af'),
            spaceAfter=10,
            spaceBefore=15,
            fontName='Helvetica-Bold'
        )
        
        # Title
        story.append(Paragraph("Facial Recognition System", title_style))
        story.append(Paragraph("Performance Analysis Report", subtitle_style))
        story.append(Spacer(1, 0.3*inch))
        
        # 1. System Overview
        story.append(Paragraph("1. System Overview", heading_style))
        
        system_data = [
            ["System Name:", self.system_name],
            ["Version:", self.version],
            ["Model Architecture:", self.model_type],
            ["Training Dataset:", self.dataset]
        ]
        
        system_table = Table(system_data, colWidths=[2*inch, 4*inch])
        system_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#eff6ff')),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
            ('ALIGN', (1, 0), (1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey)
        ]))
        
        story.append(system_table)
        story.append(Spacer(1, 0.2*inch))
        
        # 2. Model Performance Metrics
        story.append(Paragraph("2. Model Performance Metrics", heading_style))
        
        performance_data = [
            ["Training Accuracy:", f"{self.training_accuracy}%"],
            ["Validation Accuracy:", f"{self.validation_accuracy}%"],
            ["Test Accuracy:", f"{self.test_accuracy}%"],
            ["Precision:", f"{self.precision}%"],
            ["Recall:", f"{self.recall}%"],
            ["F1-Score:", f"{self.f1_score}%"]
        ]
        
        performance_table = Table(performance_data, colWidths=[2*inch, 4*inch])
        performance_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f0fdf4')),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
            ('ALIGN', (1, 0), (1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey)
        ]))
        
        story.append(performance_table)
        story.append(Spacer(1, 0.2*inch))
        
        # Add performance chart
        perf_chart = self.create_performance_chart()
        perf_img = Image(perf_chart, width=5.5*inch, height=2.75*inch)
        story.append(perf_img)
        story.append(Spacer(1, 0.2*inch))
        
        # 3. Speed and Response Time Analysis
        story.append(Paragraph("3. Speed and Response Time Analysis", heading_style))
        
        speed_data = [
            ["Average Response Time:", f"{self.avg_response_time} ms"],
            ["Minimum Response Time:", f"{self.min_response_time} ms"],
            ["Maximum Response Time:", f"{self.max_response_time} ms"],
            ["System Throughput:", f"{self.throughput} faces/second"],
            ["Processing Speed:", f"{1000/self.avg_response_time:.2f} fps"]
        ]
        
        speed_table = Table(speed_data, colWidths=[2*inch, 4*inch])
        speed_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#fef3c7')),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
            ('ALIGN', (1, 0), (1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey)
        ]))
        
        story.append(speed_table)
        story.append(Spacer(1, 0.2*inch))
        
        # Add speed chart
        speed_chart = self.create_speed_chart()
        speed_img = Image(speed_chart, width=5.5*inch, height=2.75*inch)
        story.append(speed_img)
        story.append(Spacer(1, 0.2*inch))
        
        # 4. Error Analysis
        story.append(Paragraph("4. Error Analysis", heading_style))
        
        error_data = [
            ["False Positive Rate:", f"{self.false_positive_rate}%"],
            ["False Negative Rate:", f"{self.false_negative_rate}%"],
            ["Face Detection Rate:", f"{self.detection_rate}%"],
            ["Total Faces Processed:", str(self.total_faces)]
        ]
        
        error_table = Table(error_data, colWidths=[2*inch, 4*inch])
        error_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#fee2e2')),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
            ('ALIGN', (1, 0), (1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey)
        ]))
        
        story.append(error_table)
        story.append(Spacer(1, 0.2*inch))
        
        # 5. Statistical Summary
        story.append(Paragraph("5. Statistical Summary", heading_style))
        
        successful_detections = int(self.total_faces * self.detection_rate / 100)
        failed_detections = self.total_faces - successful_detections
        efficiency_rating = (self.test_accuracy + self.detection_rate) / 2
        
        summary_text = f"""
        • Successfully detected: {successful_detections} faces<br/>
        • Failed detections: {failed_detections} faces<br/>
        • Average processing speed: {1000/self.avg_response_time:.2f} fps<br/>
        • System efficiency rating: {efficiency_rating:.1f}%<br/>
        """
        
        story.append(Paragraph(summary_text, styles['Normal']))
        story.append(Spacer(1, 0.2*inch))
        
        # 6. Technical Specifications
        story.append(Paragraph("6. Technical Specifications", heading_style))
        
        tech_specs = """
        • Model: Deep Convolutional Neural Network<br/>
        • Framework: TensorFlow/Keras<br/>
        • Image Input Size: 160x160 RGB<br/>
        • Embedding Dimension: 128-dimensional vector<br/>
        • Distance Metric: Euclidean Distance<br/>
        • Threshold: 0.6 (configurable)<br/>
        """
        
        story.append(Paragraph(tech_specs, styles['Normal']))
        story.append(Spacer(1, 0.2*inch))
        
        # 7. Conclusion
        story.append(Paragraph("7. Conclusion", heading_style))
        
        conclusion = f"""
        The facial recognition system demonstrates high accuracy ({self.test_accuracy}%) with efficient 
        processing times (avg. {self.avg_response_time}ms). The system maintains a balanced performance 
        between precision ({self.precision}%) and recall ({self.recall}%), making it suitable for 
        real-world applications. The low false positive rate of {self.false_positive_rate}% ensures 
        reliable identity verification. With a detection rate of {self.detection_rate}% and throughput 
        of {self.throughput} faces per second, the system is capable of handling real-time facial 
        recognition tasks effectively.
        """
        
        story.append(Paragraph(conclusion, styles['Normal']))
        story.append(Spacer(1, 0.3*inch))
        
        # Footer
        footer_style = ParagraphStyle(
            'Footer',
            parent=styles['Normal'],
            fontSize=8,
            textColor=colors.grey,
            alignment=TA_CENTER
        )
        
        story.append(Paragraph(f"Report Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", 
                              footer_style))
        
        # Build PDF
        doc.build(story)
        print(f"✅ Report generated successfully: {filename}")


if __name__ == "__main__":
    # Create report instance
    report = FacialRecognitionReport()
    
    # You can customize the values before generating
    # report.system_name = "Your System Name"
    # report.test_accuracy = 96.5
    # report.avg_response_time = 120
    # ... etc
    
    # Generate the PDF report
    report.generate_report()
    
    print("\n📊 Report includes:")
    print("  - System Overview")
    print("  - Model Performance Metrics (with chart)")
    print("  - Speed and Response Time Analysis (with chart)")
    print("  - Error Analysis")
    print("  - Statistical Summary")
    print("  - Technical Specifications")
    print("  - Conclusion")