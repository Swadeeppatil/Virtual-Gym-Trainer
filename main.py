import sys
import os

# Clean up sys.path to prevent naming collision with root 'main.py'
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != os.path.abspath(current_dir)]

trainer_dir = os.path.join(current_dir, "ai_fitness_trainer")
sys.path.insert(0, trainer_dir)

# Import the main application class and launch PyQt5
from main import FitnessTrainerApp
from PyQt5.QtWidgets import QApplication

from PyQt5.QtGui import QFont

if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # Check if Outfit font is available, otherwise default to Segoe UI
    font = QFont("Outfit")
    if font.exactMatch():
        app.setFont(font)
    else:
        app.setFont(QFont("Segoe UI"))
        
    window = FitnessTrainerApp()
    window.show()
    sys.exit(app.exec_())
