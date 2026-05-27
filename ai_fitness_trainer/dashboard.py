import sys
import csv
from datetime import datetime
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QTableWidget, QTableWidgetItem, QHeaderView, QFrame,
                             QPushButton, QFileDialog, QMessageBox, QProgressBar,
                             QLineEdit, QFormLayout)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QColor, QTextDocument
from PyQt5.QtPrintSupport import QPrinter
import matplotlib
matplotlib.use('Qt5Agg')
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import numpy as np

class MopedChartCanvas(FigureCanvas):
    """
    Custom Matplotlib Canvas styled for dark mode dashboards.
    """
    def __init__(self, parent=None, width=5, height=4, dpi=100):
        # Configure dark-themed matplotlib parameters
        fig = Figure(figsize=(width, height), dpi=dpi, facecolor='#121216')
        self.axes = fig.add_subplot(111, facecolor='#121216')
        
        # Style grid and spines
        self.axes.spines['top'].set_visible(False)
        self.axes.spines['right'].set_visible(False)
        self.axes.spines['left'].set_color('#44444c')
        self.axes.spines['bottom'].set_color('#44444c')
        self.axes.tick_params(colors='#a0a0ab', labelsize=8)
        self.axes.grid(True, color='#282830', linestyle='--', alpha=0.5)
        
        super().__init__(fig)
        self.setParent(parent)
        fig.tight_layout()

class DashboardWidget(QWidget):
    def __init__(self, db_manager, parent=None):
        super().__init__(parent)
        self.db = db_manager
        self.user_id = None
        self.init_ui()

    def set_user(self, user_id):
        self.user_id = user_id
        self.refresh_dashboard()

    def init_ui(self):
        # Layouts
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(15)
        
        # Dashboard Title Header
        header_layout = QHBoxLayout()
        
        self.title = QLabel("AI Fitness Analytics Dashboard")
        self.title.setFont(QFont("Outfit", 20, QFont.Bold))
        self.title.setStyleSheet("color: #00F0FF; padding-bottom: 5px;")
        header_layout.addWidget(self.title)
        header_layout.addStretch()
        
        # Export Buttons
        self.btn_export_pdf = QPushButton("Export PDF Report")
        self.btn_export_pdf.setFont(QFont("Outfit", 9, QFont.Bold))
        self.btn_export_pdf.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #00F0FF;
                border: 1px solid #00F0FF40;
                border-radius: 6px;
                padding: 6px 14px;
            }
            QPushButton:hover {
                background-color: #00F0FF20;
                border: 1px solid #00F0FF;
            }
        """)
        self.btn_export_pdf.clicked.connect(self.export_to_pdf)
        
        self.btn_export_csv = QPushButton("Export CSV Log")
        self.btn_export_csv.setFont(QFont("Outfit", 9, QFont.Bold))
        self.btn_export_csv.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #39FF14;
                border: 1px solid #39FF1440;
                border-radius: 6px;
                padding: 6px 14px;
                margin-left: 8px;
            }
            QPushButton:hover {
                background-color: #39FF1420;
                border: 1px solid #39FF14;
            }
        """)
        self.btn_export_csv.clicked.connect(self.export_to_csv)
        
        header_layout.addWidget(self.btn_export_pdf)
        header_layout.addWidget(self.btn_export_csv)
        
        main_layout.addLayout(header_layout)

        # 1. Metric Cards Row
        metrics_layout = QHBoxLayout()
        metrics_layout.setSpacing(15)
        
        self.card_workouts = self.create_metric_card("Total Workouts", "0", "#00F0FF")
        self.card_calories = self.create_metric_card("Calories Burned", "0 kcal", "#39FF14")
        self.card_duration = self.create_metric_card("Active Time", "0 mins", "#FF007F")
        self.card_accuracy = self.create_metric_card("Form Accuracy", "0%", "#FFD700")
        
        metrics_layout.addWidget(self.card_workouts)
        metrics_layout.addWidget(self.card_calories)
        metrics_layout.addWidget(self.card_duration)
        metrics_layout.addWidget(self.card_accuracy)
        
        main_layout.addLayout(metrics_layout)

        # Daily Target Goals Container Card
        self.goals_container = QFrame()
        self.goals_container.setStyleSheet("background-color: #1e1e24; border-radius: 12px; border: 1px solid #2d2d35; padding: 12px;")
        gc_layout = QHBoxLayout(self.goals_container)
        gc_layout.setContentsMargins(15, 10, 15, 10)
        gc_layout.setSpacing(20)
        
        lbl_goals_title = QLabel("DAILY TARGETS:")
        lbl_goals_title.setFont(QFont("Outfit", 9, QFont.Bold))
        lbl_goals_title.setStyleSheet("color: #00F0FF; border: none; letter-spacing: 0.5px;")
        gc_layout.addWidget(lbl_goals_title)
        
        # Progress 1: Calories
        self.lbl_goal_cals = QLabel("Calories: 0 / 500 kcal")
        self.lbl_goal_cals.setFont(QFont("Outfit", 9))
        self.lbl_goal_cals.setStyleSheet("color: #ffffff; border: none;")
        self.bar_goal_cals = QProgressBar()
        self.bar_goal_cals.setRange(0, 100)
        self.bar_goal_cals.setValue(0)
        self.bar_goal_cals.setFixedHeight(12)
        self.bar_goal_cals.setTextVisible(False)
        self.bar_goal_cals.setStyleSheet("""
            QProgressBar {
                background-color: #121216;
                border: 1px solid #2d2d35;
                border-radius: 6px;
            }
            QProgressBar::chunk {
                background-color: #39FF14;
                border-radius: 6px;
            }
        """)
        
        # Progress 2: Duration
        self.lbl_goal_dur = QLabel("Time: 0 / 30m")
        self.lbl_goal_dur.setFont(QFont("Outfit", 9))
        self.lbl_goal_dur.setStyleSheet("color: #ffffff; border: none;")
        self.bar_goal_dur = QProgressBar()
        self.bar_goal_dur.setRange(0, 100)
        self.bar_goal_dur.setValue(0)
        self.bar_goal_dur.setFixedHeight(12)
        self.bar_goal_dur.setTextVisible(False)
        self.bar_goal_dur.setStyleSheet("""
            QProgressBar {
                background-color: #121216;
                border: 1px solid #2d2d35;
                border-radius: 6px;
            }
            QProgressBar::chunk {
                background-color: #FF007F;
                border-radius: 6px;
            }
        """)
        
        # Progress 3: Reps
        self.lbl_goal_reps = QLabel("Reps: 0 / 100")
        self.lbl_goal_reps.setFont(QFont("Outfit", 9))
        self.lbl_goal_reps.setStyleSheet("color: #ffffff; border: none;")
        self.bar_goal_reps = QProgressBar()
        self.bar_goal_reps.setRange(0, 100)
        self.bar_goal_reps.setValue(0)
        self.bar_goal_reps.setFixedHeight(12)
        self.bar_goal_reps.setTextVisible(False)
        self.bar_goal_reps.setStyleSheet("""
            QProgressBar {
                background-color: #121216;
                border: 1px solid #2d2d35;
                border-radius: 6px;
            }
            QProgressBar::chunk {
                background-color: #FFD700;
                border-radius: 6px;
            }
        """)
        
        # Modify Goal Button
        self.btn_mod_goal = QPushButton("🎯 Set Goals")
        self.btn_mod_goal.setFont(QFont("Outfit", 9, QFont.Bold))
        self.btn_mod_goal.setStyleSheet("""
            QPushButton {
                background-color: #121216;
                color: #00F0FF;
                border: 1px solid #00F0FF40;
                border-radius: 6px;
                padding: 6px 12px;
            }
            QPushButton:hover {
                background-color: #00F0FF15;
                border: 1px solid #00F0FF;
            }
        """)
        self.btn_mod_goal.clicked.connect(self.modify_daily_goals)
        
        # Pack layouts
        goal_cals_v = QVBoxLayout()
        goal_cals_v.addWidget(self.lbl_goal_cals)
        goal_cals_v.addWidget(self.bar_goal_cals)
        
        goal_dur_v = QVBoxLayout()
        goal_dur_v.addWidget(self.lbl_goal_dur)
        goal_dur_v.addWidget(self.bar_goal_dur)
        
        goal_reps_v = QVBoxLayout()
        goal_reps_v.addWidget(self.lbl_goal_reps)
        goal_reps_v.addWidget(self.bar_goal_reps)
        
        gc_layout.addLayout(goal_cals_v, 1)
        gc_layout.addLayout(goal_dur_v, 1)
        gc_layout.addLayout(goal_reps_v, 1)
        gc_layout.addWidget(self.btn_mod_goal)
        
        main_layout.addWidget(self.goals_container)

        # 2. Charts Row
        charts_layout = QHBoxLayout()
        charts_layout.setSpacing(15)
        
        # Left Chart Container: Weekly Progress
        chart_left_container = QFrame()
        chart_left_container.setStyleSheet("background-color: #1e1e24; border-radius: 12px; border: 1px solid #2d2d35;")
        cl_layout = QVBoxLayout(chart_left_container)
        cl_label = QLabel("Weekly Calorie Burn (kcal)")
        cl_label.setFont(QFont("Outfit", 12, QFont.Bold))
        cl_label.setStyleSheet("color: #ffffff; border: none; padding: 5px;")
        cl_layout.addWidget(cl_label)
        self.canvas_weekly = MopedChartCanvas(self, width=5, height=3)
        cl_layout.addWidget(self.canvas_weekly)
        
        # Right Chart Container: Exercise Distribution
        chart_right_container = QFrame()
        chart_right_container.setStyleSheet("background-color: #1e1e24; border-radius: 12px; border: 1px solid #2d2d35;")
        cr_layout = QVBoxLayout(chart_right_container)
        cr_label = QLabel("Exercise Activity Breakdown")
        cr_label.setFont(QFont("Outfit", 12, QFont.Bold))
        cr_label.setStyleSheet("color: #ffffff; border: none; padding: 5px;")
        cr_layout.addWidget(cr_label)
        self.canvas_dist = MopedChartCanvas(self, width=5, height=3)
        cr_layout.addWidget(self.canvas_dist)
        
        charts_layout.addWidget(chart_left_container, 1)
        charts_layout.addWidget(chart_right_container, 1)
        main_layout.addLayout(charts_layout)

        # 3. Workout Logs Table (Bottom)
        table_container = QFrame()
        table_container.setStyleSheet("background-color: #1e1e24; border-radius: 12px; border: 1px solid #2d2d35;")
        table_layout = QVBoxLayout(table_container)
        table_label = QLabel("Recent Workout Sessions Log")
        table_label.setFont(QFont("Outfit", 12, QFont.Bold))
        table_label.setStyleSheet("color: #ffffff; border: none; padding: 5px;")
        table_layout.addWidget(table_label)
        
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["Timestamp", "Exercise", "Reps/Sets", "Duration", "Calories", "Accuracy"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setStyleSheet("""
            QTableWidget {
                background-color: #121216;
                color: #e0e0e0;
                gridline-color: #282830;
                border: none;
                border-radius: 8px;
            }
            QHeaderView::section {
                background-color: #1e1e24;
                color: #00F0FF;
                padding: 6px;
                border: 1px solid #282830;
                font-weight: bold;
            }
            QTableWidget::item {
                padding: 6px;
            }
        """)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        table_layout.addWidget(self.table)
        
        main_layout.addWidget(table_container, 1)

    def create_metric_card(self, title, val, color):
        card = QFrame()
        card.setFixedHeight(90)
        card.setStyleSheet(f"""
            QFrame {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #1e1e24, stop:1 #15151c);
                border-radius: 12px;
                border: 1px solid {color}40;
            }}
            QFrame:hover {{
                border: 1.5px solid {color};
            }}
        """)
        
        layout = QVBoxLayout(card)
        layout.setContentsMargins(15, 10, 15, 10)
        layout.setSpacing(5)
        
        lbl_title = QLabel(title)
        lbl_title.setFont(QFont("Outfit", 10))
        lbl_title.setStyleSheet("color: #8c8c9a; border: none;")
        
        lbl_val = QLabel(val)
        lbl_val.setFont(QFont("Outfit", 18, QFont.Bold))
        lbl_val.setStyleSheet(f"color: {color}; border: none;")
        
        layout.addWidget(lbl_title)
        layout.addWidget(lbl_val)
        
        # Save reference to update value later
        card.value_label = lbl_val
        return card

    def refresh_dashboard(self):
        if not self.user_id:
            return
            
        # Get historical summaries
        workouts = self.db.get_workout_history(self.user_id, limit=50)
        summary = self.db.get_daily_summary(self.user_id)
        
        # Update Daily Progress Goals
        goals = summary['goals']
        cal_goal = goals['calorie_goal']
        dur_goal = goals['duration_goal']
        rep_goal = goals['reps_goal']
        
        cal_val = summary['total_calories']
        dur_val = summary['total_duration']
        rep_val = summary['total_reps']
        
        cal_pct = min(100, int((cal_val / cal_goal) * 100)) if cal_goal > 0 else 0
        dur_pct = min(100, int((dur_val / dur_goal) * 100)) if dur_goal > 0 else 0
        rep_pct = min(100, int((rep_val / rep_goal) * 100)) if rep_goal > 0 else 0
        
        self.lbl_goal_cals.setText(f"Calories: {cal_val:.1f} / {cal_goal} kcal")
        self.bar_goal_cals.setValue(cal_pct)
        
        self.lbl_goal_dur.setText(f"Time: {dur_val // 60} / {dur_goal // 60}m")
        self.bar_goal_dur.setValue(dur_pct)
        
        self.lbl_goal_reps.setText(f"Reps: {rep_val} / {rep_goal}")
        self.bar_goal_reps.setValue(rep_pct)
        
        # Update Metric Cards
        total_workouts = len(workouts)
        total_calories = sum(w['calories'] for w in workouts)
        total_duration = sum(w['duration'] for w in workouts)
        avg_accuracy = np.mean([w['accuracy_score'] for w in workouts]) if workouts else 0.0
        
        self.card_workouts.value_label.setText(str(total_workouts))
        self.card_calories.value_label.setText(f"{total_calories:.1f} kcal")
        self.card_duration.value_label.setText(f"{total_duration // 60}m {total_duration % 60}s")
        self.card_accuracy.value_label.setText(f"{avg_accuracy:.1f}%")
        
        # Update Table Log
        self.table.setRowCount(0)
        for i, w in enumerate(workouts):
            self.table.insertRow(i)
            # Format time
            dt = w['timestamp'].split(".")[0] # Clean float seconds
            self.table.setItem(i, 0, QTableWidgetItem(dt))
            self.table.setItem(i, 1, QTableWidgetItem(w['exercise_name'].title().replace("_", " ")))
            self.table.setItem(i, 2, QTableWidgetItem(f"{w['reps']} reps / {w['sets']} sets"))
            self.table.setItem(i, 3, QTableWidgetItem(f"{w['duration']}s"))
            self.table.setItem(i, 4, QTableWidgetItem(f"{w['calories']:.1f} kcal"))
            
            acc_item = QTableWidgetItem(f"{w['accuracy_score']:.1f}%")
            if w['accuracy_score'] >= 85:
                acc_item.setForeground(QColor("#39FF14"))
            elif w['accuracy_score'] >= 65:
                acc_item.setForeground(QColor("#FFD700"))
            else:
                acc_item.setForeground(QColor("#FF007F"))
            self.table.setItem(i, 5, acc_item)
            
        # Draw Matplotlib Graphs
        self.draw_weekly_calories_chart()
        self.draw_distribution_chart(workouts)

    def draw_weekly_calories_chart(self):
        ax = self.canvas_weekly.axes
        ax.clear()
        ax.set_facecolor('#121216')
        
        # Get weekly calorie totals from database
        weekly_data = self.db.get_weekly_calories(self.user_id)
        days = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
        calories = [weekly_data.get(str(i), 0.0) for i in range(7)]
        
        # Plot styled bar chart
        bars = ax.bar(days, calories, color='#39FF14', alpha=0.8, edgecolor='#00F0FF', width=0.5, linewidth=1.5)
        
        # Add values on top of bars
        for bar in bars:
            height = bar.get_height()
            if height > 0:
                ax.text(bar.get_x() + bar.get_width()/2.0, height + 2, f'{int(height)}', 
                        ha='center', va='bottom', color='#ffffff', fontsize=8)
                
        ax.set_ylabel("Calories Burned (kcal)", color='#a0a0ab')
        ax.tick_params(colors='#a0a0ab')
        ax.spines['left'].set_color('#44444c')
        ax.spines['bottom'].set_color('#44444c')
        self.canvas_weekly.draw()

    def draw_distribution_chart(self, workouts):
        ax = self.canvas_dist.axes
        ax.clear()
        ax.set_facecolor('#121216')
        
        if not workouts:
            ax.text(0.5, 0.5, "No workout logs found.", ha='center', va='center', color='#8c8c9a', fontsize=10)
            self.canvas_dist.draw()
            return
            
        # Count frequency of each exercise
        counts = {}
        for w in workouts:
            name = w['exercise_name'].title().replace("_", " ")
            counts[name] = counts.get(name, 0) + 1
            
        labels = list(counts.keys())
        values = list(counts.values())
        
        # Pie chart or horizontal bar chart depending on number of categories
        y_pos = np.arange(len(labels))
        ax.barh(y_pos, values, color='#00F0FF', alpha=0.8, height=0.4, edgecolor='#FF007F')
        ax.set_yticks(y_pos)
        ax.set_yticklabels(labels, color='#ffffff')
        ax.set_xlabel("Sessions Completed", color='#a0a0ab')
        ax.spines['left'].set_color('#44444c')
        ax.spines['bottom'].set_color('#44444c')
        
        self.canvas_dist.draw()
        
    def export_to_pdf(self):
        if not self.user_id:
            QMessageBox.warning(self, "Export Error", "No active profile to export.")
            return
            
        import os
        from datetime import datetime
        
        # Determine workspace reports directory
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        reports_dir = os.path.join(project_root, "reports")
        os.makedirs(reports_dir, exist_ok=True)
        
        user = self.db.get_user(self.user_id)
        username_slug = user['name'].lower().replace(" ", "_")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        filename = f"report_{username_slug}_{timestamp}.pdf"
        file_path = os.path.join(reports_dir, filename)
        
        workouts = self.db.get_workout_history(self.user_id, limit=100)
        
        # Design a premium printable HTML layout for gym coaching
        html = f"""
        <html>
        <head>
            <style>
                body {{ font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif; margin: 30px; color: #111111; background-color: #ffffff; }}
                .container {{ max-width: 800px; margin: 0 auto; }}
                h1 {{ color: #008080; text-align: center; font-size: 24pt; font-weight: bold; margin-bottom: 5px; }}
                .subtitle {{ text-align: center; color: #666666; font-size: 10pt; margin-bottom: 25px; letter-spacing: 1px; }}
                .header-bar {{ border-bottom: 3px solid #00C0D0; margin-bottom: 25px; padding-bottom: 10px; }}
                .user-table {{ width: 100%; border: none; margin-bottom: 25px; }}
                .user-table td {{ padding: 6px; font-size: 11pt; color: #222222; }}
                .summary-grid {{ display: table; width: 100%; margin-bottom: 30px; }}
                .summary-card {{ display: table-cell; background-color: #f3f4f6; padding: 15px; border-radius: 8px; border: 1px solid #d1d5db; text-align: center; width: 25%; }}
                .summary-card-title {{ font-size: 9pt; color: #4b5563; font-weight: bold; margin-bottom: 6px; text-transform: uppercase; }}
                .summary-card-value {{ font-size: 15pt; color: #0d9488; font-weight: bold; }}
                table {{ width: 100%; border-collapse: collapse; margin-top: 15px; }}
                th {{ background-color: #1f2937; color: #ffffff; padding: 10px; text-align: left; font-size: 10pt; font-weight: bold; border: 1px solid #111111; }}
                td {{ padding: 10px; border-bottom: 1px solid #e5e7eb; font-size: 10pt; color: #333333; }}
                .footer {{ text-align: center; font-size: 9pt; color: #9ca3af; margin-top: 40px; border-top: 1px solid #e5e7eb; padding-top: 15px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header-bar">
                    <h1>AURA FIT AI</h1>
                    <div class="subtitle">VIRTUAL TRAINING PERFORMANCE ANALYTICS REPORT</div>
                </div>
                
                <table class="user-table">
                    <tr>
                        <td><strong>Athlete:</strong> {user['name']}</td>
                        <td><strong>Biometrics:</strong> {user['height']} cm | {user['weight']} kg</td>
                    </tr>
                    <tr>
                        <td><strong>Target Goal:</strong> {user['goal']}</td>
                        <td><strong>Fitness Level:</strong> {user['level']}</td>
                    </tr>
                    <tr>
                        <td><strong>Date Generated:</strong> {datetime.now().strftime("%Y-%m-%d %H:%M")}</td>
                        <td><strong>Physiology:</strong> {user['age']} Years | {user['gender']}</td>
                    </tr>
                </table>
                
                <div class="summary-grid">
                    <div class="summary-card" style="border-left: 3px solid #00F0FF;">
                        <div class="summary-card-title">Completed</div>
                        <div class="summary-card-value">{len(workouts)} Sessions</div>
                    </div>
                    <div class="summary-card" style="border-left: 3px solid #39FF14; margin-left: 10px;">
                        <div class="summary-card-title">Calories</div>
                        <div class="summary-card-value">{sum(w['calories'] for w in workouts):.1f} kcal</div>
                    </div>
                    <div class="summary-card" style="border-left: 3px solid #FF007F; margin-left: 10px;">
                        <div class="summary-card-title">Duration</div>
                        <div class="summary-card-value">{sum(w['duration'] for w in workouts) // 60}m {sum(w['duration'] for w in workouts) % 60}s</div>
                    </div>
                    <div class="summary-card" style="border-left: 3px solid #FFD700; margin-left: 10px;">
                        <div class="summary-card-title">Avg Form</div>
                        <div class="summary-card-value">{np.mean([w['accuracy_score'] for w in workouts]) if workouts else 0.0:.1f}%</div>
                    </div>
                </div>
                
                <h3>Recent Workout History Logs</h3>
                <table>
                    <thead>
                        <tr>
                            <th>Date / Time</th>
                            <th>Exercise</th>
                            <th>Rep / Set Count</th>
                            <th>Duration</th>
                            <th>Energy Burned</th>
                            <th>Form Accuracy</th>
                        </tr>
                    </thead>
                    <tbody>
        """
        for w in workouts:
            dt = w['timestamp'].split(".")[0]
            html += f"""
                    <tr>
                        <td>{dt}</td>
                        <td>{w['exercise_name'].title().replace("_", " ")}</td>
                        <td>{w['reps']} reps / {w['sets']} sets</td>
                        <td>{w['duration']}s</td>
                        <td>{w['calories']:.1f} kcal</td>
                        <td>{w['accuracy_score']:.1f}%</td>
                    </tr>
            """
            
        html += """
                    </tbody>
                </table>
                
                <div class="footer">
                    Generated automatically by AURA FIT AI. Keep up the high form compliance and stay healthy!
                </div>
            </div>
        </body>
        </html>
        """
        
        doc = QTextDocument()
        doc.setHtml(html)
        
        printer = QPrinter()
        printer.setOutputFormat(QPrinter.PdfFormat)
        printer.setOutputFileName(file_path)
        
        doc.print_(printer)
        QMessageBox.information(self, "Export Success", f"PDF workout summary report exported automatically to:\n{file_path}")
        
        # Auto-open generated file
        try:
            os.startfile(file_path)
        except Exception:
            pass

    def export_to_csv(self):
        if not self.user_id:
            QMessageBox.warning(self, "Export Error", "No active profile to export.")
            return
            
        import os
        from datetime import datetime
        
        # Determine workspace reports directory
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        reports_dir = os.path.join(project_root, "reports")
        os.makedirs(reports_dir, exist_ok=True)
        
        user = self.db.get_user(self.user_id)
        username_slug = user['name'].lower().replace(" ", "_")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        filename = f"report_{username_slug}_{timestamp}.csv"
        file_path = os.path.join(reports_dir, filename)
        
        workouts = self.db.get_workout_history(self.user_id, limit=500)
        
        try:
            with open(file_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(["Timestamp", "Exercise Name", "Reps Completed", "Sets Completed", "Duration (s)", "Calories Burned (kcal)", "Accuracy (%)", "Intensity"])
                for w in workouts:
                    writer.writerow([
                        w['timestamp'],
                        w['exercise_name'].title().replace("_", " "),
                        w['reps'],
                        w['sets'],
                        w['duration'],
                        w['calories'],
                        w['accuracy_score'],
                        w['intensity']
                    ])
            QMessageBox.information(self, "Export Success", f"CSV workout history exported automatically to:\n{file_path}")
            
            # Auto-open generated file
            try:
                os.path.join(reports_dir, filename)
                os.startfile(file_path)
            except Exception:
                pass
        except Exception as e:
            QMessageBox.critical(self, "Export Error", f"Failed to save CSV file: {str(e)}")

    def modify_daily_goals(self):
        from PyQt5.QtWidgets import QDialog, QDialogButtonBox
        dialog = QDialog(self)
        dialog.setWindowTitle("Set Daily Training Goals")
        dialog.setStyleSheet("background-color: #1e1e24; color: #ffffff;")
        form = QFormLayout(dialog)
        
        input_cals = QLineEdit()
        input_cals.setText("500")
        input_dur = QLineEdit()
        input_dur.setText("30")
        input_reps = QLineEdit()
        input_reps.setText("100")
        
        for w in [input_cals, input_dur, input_reps]:
            w.setStyleSheet("background-color: #121216; color: #ffffff; padding: 6px; border: 1px solid #2d2d35; border-radius: 4px;")
            
        form.addRow(QLabel("Daily Calorie Target (kcal):"), input_cals)
        form.addRow(QLabel("Daily Duration Target (mins):"), input_dur)
        form.addRow(QLabel("Daily Repetitions Target:"), input_reps)
        
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel, dialog)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        
        buttons.setStyleSheet("""
            QPushButton {
                background-color: #00F0FF;
                color: #121216;
                padding: 6px 14px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #39FF14;
            }
        """)
        form.addRow(buttons)
        
        if dialog.exec_() == QDialog.Accepted:
            try:
                cals = float(input_cals.text())
                dur = int(input_dur.text()) * 60 # Convert minutes to seconds
                reps = int(input_reps.text())
                
                self.db.set_daily_goal(self.user_id, cals, dur, reps)
                self.refresh_dashboard()
                QMessageBox.information(self, "Success", "Daily goals updated successfully!")
            except ValueError:
                QMessageBox.warning(self, "Error", "Invalid inputs. Please enter numeric values.")
