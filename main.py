import toml
import json
import sqlite3
import logging
import ast
import os
import requests
import time
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from enum import Enum
import google.generativeai as genai
from dotenv import load_dotenv

# --- الإعداد الأولي ---
# تحميل متغيرات البيئة من ملف .env
load_dotenv()

# التأكد من وجود المجلدات اللازمة
os.makedirs("logs", exist_ok=True)
os.makedirs("reports", exist_ok=True)
os.makedirs("data", exist_ok=True)

# ==================== ENUMS ====================
class APIProvider(Enum):
    GEMINI = "gemini"
    OPENROUTER = "openrouter"
    HUGGINGFACE = "huggingface"

class APIStatus(Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    DOWN = "down"

# ==================== LOGGER ====================
class QodoLogger:
    @staticmethod
    def setup(name: str = "qodo") -> logging.Logger:
        logger = logging.getLogger(name)
        if not logger.handlers:
            log_file = f"logs/qodo_{datetime.now().strftime('%Y%m%d')}.log"
            handler = logging.FileHandler(log_file, encoding='utf-8')
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)
        return logger

# ==================== API HEALTH MONITOR ====================
class APIHealthMonitor:
    """Monitors health of all API providers"""
    def __init__(self):
        self.logger = QodoLogger.setup("HealthMonitor")
        self.health_status: Dict[APIProvider, Dict] = {
            provider: {
                "status": APIStatus.HEALTHY, "last_check": datetime.now(),
                "success_rate": 100.0, "avg_response_time": 1.0,
                "request_count": 0, "error_count": 0
            } for provider in APIProvider
        }

    def record_success(self, provider: APIProvider, response_time: float):
        stats = self.health_status[provider]
        stats["request_count"] += 1
        stats["success_rate"] = ((stats["request_count"] - stats["error_count"]) / stats["request_count"]) * 100
        stats["avg_response_time"] = (stats["avg_response_time"] * (stats["request_count"] - 1) + response_time) / stats["request_count"]
        stats["status"] = APIStatus.HEALTHY if stats["success_rate"] > 70 else APIStatus.DEGRADED
        self.logger.info(f"{provider.value}: Success ✅ (Rate: {stats['success_rate']:.1f}%)")

    def record_failure(self, provider: APIProvider):
        stats = self.health_status[provider]
        stats["request_count"] += 1 # A failed attempt is still a request
        stats["error_count"] += 1
        stats["success_rate"] = ((stats["request_count"] - stats["error_count"]) / stats["request_count"]) * 100
        stats["status"] = APIStatus.DOWN if stats["success_rate"] < 30 else APIStatus.DEGRADED
        self.logger.warning(f"{provider.value}: Failure ❌ (Rate: {stats['success_rate']:.1f}%)")

    def get_best_provider(self) -> APIProvider:
        available = [p for p, s in self.health_status.items() if s["status"] != APIStatus.DOWN]
        if not available:
            self.logger.critical("All APIs are down! Attempting recovery with default (Gemini).")
            return APIProvider.GEMINI

        scores = {}
        for provider in available:
            stats = self.health_status[provider]
            speed_score = max(0, 100 - (stats["avg_response_time"] * 20)) # Lower response time is better
            score = (stats["success_rate"] * 0.7) + (speed_score * 0.3) # Success rate is more important
            scores[provider] = score

        best = max(scores, key=scores.get)
        self.logger.info(f"Best provider selected: {best.value} (Score: {scores[best]:.1f})")
        return best

    def get_status(self) -> Dict:
        return {
            provider.value: {
                "status": stats["status"].value,
                "success_rate": f"{stats['success_rate']:.1f}%",
                "avg_response_time": f"{stats['avg_response_time']:.2f}s",
                "total_requests": stats["request_count"],
                "errors": stats["error_count"]
            } for provider, stats in self.health_status.items()
        }

# ==================== INTELLIGENT LOAD BALANCER ====================
class IntelligentLoadBalancer:
    """Manages multiple AI providers with intelligent routing"""
    def __init__(self, gemini_key: Optional[str], openrouter_key: Optional[str], huggingface_key: Optional[str]):
        self.logger = QodoLogger.setup("LoadBalancer")
        self.keys = {
            APIProvider.GEMINI: gemini_key,
            APIProvider.OPENROUTER: openrouter_key,
            APIProvider.HUGGINGFACE: huggingface_key
        }
        self.health_monitor = APIHealthMonitor()
        self.gemini_model = self._init_gemini()

    def _init_gemini(self) -> Optional[genai.GenerativeModel]:
        if self.keys[APIProvider.GEMINI]:
            try:
                genai.configure(api_key=self.keys[APIProvider.GEMINI])
                model = genai.GenerativeModel('gemini-1.5-pro') # Using a more recent model
                self.logger.info("✅ Gemini API initialized successfully.")
                return model
            except Exception as e:
                self.logger.error(f"❌ Gemini initialization failed: {e}")
                self.health_monitor.record_failure(APIProvider.GEMINI)
        else:
            self.logger.warning("⚠️ Gemini API key not provided. Skipping initialization.")
        return None

    def call_ai(self, prompt: str, max_retries: int = 3) -> Tuple[Optional[str], Optional[APIProvider]]:
        for attempt in range(max_retries):
            provider = self.health_monitor.get_best_provider()
            if not self.keys[provider]:
                self.logger.warning(f"Skipping {provider.value} as API key is not configured.")
                self.health_monitor.record_failure(provider) # Mark as failed to try another
                continue

            self.logger.info(f"Attempt {attempt + 1}/{max_retries}: Using {provider.value}")
            start_time = time.time()
            try:
                response = None
                if provider == APIProvider.GEMINI and self.gemini_model:
                    response = self.gemini_model.generate_content(prompt).text
                elif provider == APIProvider.OPENROUTER:
                    response = self._call_openrouter(prompt)
                elif provider == APIProvider.HUGGINGFACE:
                    response = self._call_huggingface(prompt)

                if response:
                    response_time = time.time() - start_time
                    self.health_monitor.record_success(provider, response_time)
                    return response, provider
                else:
                    raise Exception("Empty response received.")

            except Exception as e:
                self.logger.error(f"API call to {provider.value} failed: {e}")
                self.health_monitor.record_failure(provider)
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt) # Exponential backoff

        self.logger.critical("All API providers failed after multiple retries.")
        return None, None

    def _call_openrouter(self, prompt: str) -> str:
        headers = {"Authorization": f"Bearer {self.keys[APIProvider.OPENROUTER]}"}
        data = {"model": "mistralai/mistral-7b-instruct", "messages": [{"role": "user", "content": prompt}]}
        response = requests.post("https://openrouter.io/api/v1/chat/completions", headers=headers, json=data, timeout=45 )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]

    def _call_huggingface(self, prompt: str) -> str:
        headers = {"Authorization": f"Bearer {self.keys[APIProvider.HUGGINGFACE]}"}
        data = {"inputs": prompt, "parameters": {"max_new_tokens": 2000}}
        response = requests.post("https://api-inference.huggingface.co/models/mistralai/Mistral-7B-Instruct-v0.1", headers=headers, json=data, timeout=45 )
        response.raise_for_status()
        return response.json()[0]["generated_text"]

# ==================== DATABASE ====================
class DatabaseManager:
    def __init__(self, db_path: str = "data/qodo.db"):
        self.db_path = db_path
        self.logger = QodoLogger.setup("Database")
        self._init_db()

    def _execute(self, query: str, params: tuple = ()):
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(query, params)
                conn.commit()
                return cursor.fetchall()
        except sqlite3.Error as e:
            self.logger.error(f"Database error on query '{query[:30]}...': {e}")
            return None

    def _init_db(self):
        self._execute('''CREATE TABLE IF NOT EXISTS code_reviews (
            id INTEGER PRIMARY KEY, file_path TEXT, score INTEGER,
            summary TEXT, suggestions TEXT, provider TEXT, timestamp DATETIME)''')

    def insert_code_review(self, file_path: str, score: int, summary: str, suggestions: str, provider: str):
        self._execute('INSERT INTO code_reviews VALUES (NULL, ?, ?, ?, ?, ?, ?)',
            (file_path, score, summary, suggestions, provider, datetime.now()))

    def get_all_reviews(self) -> List[Dict]:
        rows = self._execute('SELECT id, file_path, score, provider, timestamp FROM code_reviews ORDER BY timestamp DESC LIMIT 20')
        if not rows: return []
        return [{'id': r[0], 'file': r[1], 'score': r[2], 'provider': r[3], 'timestamp': r[4]} for r in rows]

# ==================== CODE ANALYZER ====================
class CodeAnalyzer:
    @staticmethod
    def analyze_structure(code: str) -> Dict:
        try:
            tree = ast.parse(code)
            return {
                'functions': [node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)],
                'classes': [node.name for node in ast.walk(tree) if isinstance(node, ast.ClassDef)],
                'lines': len(code.splitlines())
            }
        except SyntaxError:
            return {'error': 'Failed to parse code.'}

# ==================== BASE AGENT ====================
class BaseAgent(ABC):
    def __init__(self, load_balancer: IntelligentLoadBalancer):
        self.load_balancer = load_balancer
        self.logger = QodoLogger.setup(self.__class__.__name__)
        self.db = DatabaseManager()

    @abstractmethod
    def execute(self, *args, **kwargs):
        pass

# ==================== CODE REVIEW AGENT ====================
class CodeReviewAgent(BaseAgent):
    def execute(self, file_path: str):
        self.logger.info(f"Executing code review for: {file_path}")
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                code = f.read()
        except (FileNotFoundError, IOError) as e:
            print(f"❌ Error reading file: {e}")
            return

        prompt = f"""As an expert code reviewer, analyze this Python code.
        Provide a structured JSON response with keys: "overall_score" (0-100),
        "summary" (one sentence), and "suggestions" (a list of strings).

        CODE:
        ```python
        {code[:4000]}
        ```
        """
        response_str, provider = self.load_balancer.call_ai(prompt)
        if not response_str or not provider:
            print("❌ AI analysis failed. Please check logs and API health.")
            return

        try:
            start = response_str.find('{')
            end = response_str.rfind('}') + 1
            analysis = json.loads(response_str[start:end])
            score = analysis.get('overall_score', 0)
            summary = analysis.get('summary', 'No summary provided.')
            suggestions = analysis.get('suggestions', [])

            self.db.insert_code_review(file_path, score, summary, json.dumps(suggestions), provider.value)
            self.show_report(file_path, score, summary, suggestions, provider.value)
        except (json.JSONDecodeError, KeyError):
            print("❌ Failed to parse AI response. Raw output:")
            print(response_str)

    def show_report(self, file_path, score, summary, suggestions, provider):
        print("\n" + "="*70)
        print("  ✅ CODE REVIEW REPORT")
        print("="*70)
        print(f"  File:       {file_path}")
        print(f"  Score:      {score}/100")
        print(f"  Analyzed by: {provider}")
        print(f"  Summary:    {summary}")
        print("\n  Suggestions:")
        if suggestions:
            for s in suggestions:
                print(f"    - {s}")
        else:
            print("    - No specific suggestions.")
        print("="*70)

# ==================== CLI ====================
class QodoCLI:
    def __init__(self):
        gemini_key = os.getenv("GEMINI_API_KEY")
        openrouter_key = os.getenv("OPENROUTER_API_KEY")
        huggingface_key = os.getenv("HUGGINGFACE_API_KEY")

        if not any([gemini_key, openrouter_key, huggingface_key]):
            print("❌ CRITICAL: No API keys found in .env file. Please create it and add your keys.")
            exit()

        self.load_balancer = IntelligentLoadBalancer(gemini_key, openrouter_key, huggingface_key)
        self.agents = {"code_review": CodeReviewAgent(self.load_balancer)}
        self.db = DatabaseManager()

    def run(self):
        while True:
            self.show_main_menu()
            choice = input("Select an option (0-4): ").strip()
            actions = {
                "1": self.code_review_menu, "2": self.show_health_status,
                "3": self.show_analytics, "4": self.show_history, "0": self.exit_program
            }
            action = actions.get(choice)
            if action:
                if action(): break
            else:
                print("❌ Invalid option!")
            input("\n⏎ Press Enter to continue...")

    def show_main_menu(self):
        print("\n" + "="*70)
        print("  🚀 QODO AI SYSTEM - Intelligent Load Balancer")
        print("="*70)
        print("  1️⃣  Code Review")
        print("  2️⃣  API Health Status")
        print("  3️⃣  Performance Analytics (Not Implemented)")
        print("  4️⃣  Review History")
        print("  0️⃣  Exit")
        print("="*70)

    def code_review_menu(self):
        file_path = input("\n📄 Enter file path to review: ").strip()
        if os.path.exists(file_path):
            print("\n⏳ Analyzing... This may take a moment.")
            self.agents["code_review"].execute(file_path)
        else:
            print(f"❌ File not found: {file_path}")

    def show_health_status(self):
        status = self.load_balancer.health_monitor.get_status()
        print("\n" + "="*70 + "\n  API HEALTH STATUS\n" + "="*70)
        for provider, stats in status.items():
            print(f"\n  {provider.upper()}:")
            for key, value in stats.items():
                print(f"    - {key.replace('_', ' ').title()}: {value}")

    def show_analytics(self):
        print("\n💡 This feature is not yet implemented.")

    def show_history(self):
        reviews = self.db.get_all_reviews()
        print("\n" + "="*70 + "\n  RECENT REVIEW HISTORY\n" + "="*70)
        if not reviews:
            print("  No review history found.")
        else:
            for r in reviews:
                print(f"  📄 {r['file']} | Score: {r['score']}/100 | By: {r['provider']} on {r['timestamp']}")

    def exit_program(self) -> bool:
        print("\n👋 Goodbye!")
        return True

# ==================== MAIN ====================
if __name__ == "__main__":
    cli = QodoCLI()
    cli.run()
