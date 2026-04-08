import os
from typing import Dict, Optional
from src.models import AgentAction


class LLMAgent:
    def __init__(self, model_name: str = "gpt-4", api_base_url: str = None, hf_token: str = None):
        self.model_name = model_name
        self.hf_token = hf_token or os.getenv("HF_TOKEN", "")
        self.api_base_url = api_base_url or os.getenv("API_BASE_URL", "")
        
        self.use_llm = bool(self.hf_token and self.api_base_url)
        
        if self.use_llm:
            try:
                from openai import OpenAI
                self.client = OpenAI(
                    api_key=self.hf_token,
                    base_url=self.api_base_url
                )
            except ImportError:
                self.use_llm = False
                self.client = None
        else:
            self.client = None

    def solve(self, bug_report: str, context: str, difficulty: str) -> AgentAction:
        if self.use_llm and self.client:
            try:
                return self._llm_solve(bug_report, context, difficulty)
            except Exception:
                return self._rule_based_solve(bug_report, context, difficulty)
        return self._rule_based_solve(bug_report, context, difficulty)
    
    def _llm_solve(self, bug_report: str, context: str, difficulty: str) -> AgentAction:
        prompt = self._build_prompt(bug_report, context, difficulty)
        
        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=[
                {"role": "system", "content": "You are an expert software engineer performing bug triage."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.0
        )
        
        response_text = response.choices[0].message.content
        return self._parse_llm_response(response_text, difficulty)
    
    def _build_prompt(self, bug_report: str, context: str, difficulty: str) -> str:
        prompt = f"""Analyze this bug report and provide a triage decision.

Bug Report: {bug_report}

Context: {context}

Provide your answer in this exact format:
Category: <category>
Priority: <priority>
Route To: <team>
"""
        
        if difficulty == "hard":
            prompt += "Fix Suggestion: <suggestion>\n"
        
        prompt += """
Available Categories: frontend_crash, backend_api_failure, database_issue, null_reference_bug, auth_bug, performance_issue, memory_leak, security_vulnerability

Available Priorities: low, medium, high

Available Teams: frontend_team, backend_team, database_team, platform_team, security_team
"""
        
        return prompt
    
    def _parse_llm_response(self, response: str, difficulty: str) -> AgentAction:
        lines = response.strip().split('\n')
        category = ""
        priority = ""
        route_to = ""
        fix_suggestion = ""
        
        for line in lines:
            if line.startswith("Category:"):
                category = line.split(":", 1)[1].strip()
            elif line.startswith("Priority:"):
                priority = line.split(":", 1)[1].strip()
            elif line.startswith("Route To:"):
                route_to = line.split(":", 1)[1].strip()
            elif line.startswith("Fix Suggestion:"):
                fix_suggestion = line.split(":", 1)[1].strip()
        
        if not category or not priority or not route_to:
            return self._rule_based_solve("", "", difficulty)
        
        return AgentAction(
            category=category,
            priority=priority,
            route_to=route_to,
            fix_suggestion=fix_suggestion
        )

    def _rule_based_solve(self, bug_report: str, context: str, difficulty: str) -> AgentAction:
        bug_lower = bug_report.lower()
        context_lower = context.lower()
        combined = bug_lower + " " + context_lower
        
        category = self._classify_category(combined)
        priority = self._classify_priority(combined, difficulty)
        route_to = self._route_team(category)
        fix_suggestion = self._generate_fix(combined, category, difficulty)
        
        return AgentAction(
            category=category,
            priority=priority,
            route_to=route_to,
            fix_suggestion=fix_suggestion
        )

    def _classify_category(self, text: str) -> str:
        if any(word in text for word in ["ui", "frontend", "react", "button", "render", "display"]):
            return "frontend_crash"
        elif any(word in text for word in ["api", "endpoint", "request", "response", "rest"]):
            return "backend_api_failure"
        elif any(word in text for word in ["database", "sql", "query", "table", "db"]):
            return "database_issue"
        elif any(word in text for word in ["null", "undefined", "reference", "pointer"]):
            return "null_reference_bug"
        elif any(word in text for word in ["auth", "login", "password", "token", "session"]):
            return "auth_bug"
        elif any(word in text for word in ["slow", "performance", "lag", "timeout", "speed"]):
            return "performance_issue"
        elif any(word in text for word in ["memory", "leak", "heap", "garbage"]):
            return "memory_leak"
        elif any(word in text for word in ["security", "vulnerability", "inject", "xss", "csrf"]):
            return "security_vulnerability"
        else:
            return "backend_api_failure"

    def _classify_priority(self, text: str, difficulty: str) -> str:
        if any(word in text for word in ["critical", "production", "down", "urgent", "crash"]):
            return "high"
        elif any(word in text for word in ["important", "affect", "user", "customer"]):
            return "medium"
        else:
            return "low"

    def _route_team(self, category: str) -> str:
        routing_map = {
            "frontend_crash": "frontend_team",
            "backend_api_failure": "backend_team",
            "database_issue": "database_team",
            "null_reference_bug": "backend_team",
            "auth_bug": "backend_team",
            "performance_issue": "platform_team",
            "memory_leak": "platform_team",
            "security_vulnerability": "security_team"
        }
        return routing_map.get(category, "backend_team")

    def _generate_fix(self, text: str, category: str, difficulty: str) -> str:
        if difficulty == "easy":
            return ""
        
        fixes = {
            "frontend_crash": "Add error boundary component and null checks for undefined props",
            "backend_api_failure": "Add proper error handling and validate request parameters",
            "database_issue": "Add database connection pooling and optimize query with indexes",
            "null_reference_bug": "Add null checks and use optional chaining",
            "auth_bug": "Implement proper JWT validation and refresh token mechanism",
            "performance_issue": "Add caching layer and optimize database queries",
            "memory_leak": "Properly dispose resources and remove event listeners",
            "security_vulnerability": "Sanitize user input and implement CSRF protection"
        }
        
        return fixes.get(category, "Investigate root cause and add appropriate error handling")
