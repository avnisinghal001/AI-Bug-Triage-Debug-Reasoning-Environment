from typing import Dict, List, Any, Tuple
from src.models import AgentAction, FeedbackDetail


class Grader:
    _MIN_REWARD = 1e-6
    _MAX_REWARD = 1.0 - 1e-6

    @staticmethod
    def _normalize_reward(reward: float) -> float:
        return min(max(reward, Grader._MIN_REWARD), Grader._MAX_REWARD)

    @staticmethod
    def grade_easy(action: AgentAction, ground_truth: Dict[str, Any]) -> Tuple[float, FeedbackDetail]:
        correct_category = ground_truth.get("category", "")
        category_match = action.category.lower() == correct_category.lower()
        
        reward = Grader._normalize_reward(1.0 if category_match else 0.0)
        
        feedback = FeedbackDetail(
            category_correct=category_match,
            category_score=reward
        )
        
        return reward, feedback

    @staticmethod
    def grade_medium(action: AgentAction, ground_truth: Dict[str, Any]) -> Tuple[float, FeedbackDetail]:
        correct_category = ground_truth.get("category", "")
        correct_priority = ground_truth.get("priority", "")
        correct_route = ground_truth.get("route_to", "")
        
        category_match = action.category.lower() == correct_category.lower()
        priority_match = action.priority.lower() == correct_priority.lower()
        route_match = action.route_to.lower() == correct_route.lower()
        
        category_score = Grader._normalize_reward(0.4 if category_match else 0.0)
        priority_score = Grader._normalize_reward(0.3 if priority_match else 0.0)
        route_score = Grader._normalize_reward(0.3 if route_match else 0.0)
        
        reward = Grader._normalize_reward(category_score + priority_score + route_score)
        
        feedback = FeedbackDetail(
            category_correct=category_match,
            priority_correct=priority_match,
            route_correct=route_match,
            category_score=category_score,
            priority_score=priority_score,
            route_score=route_score
        )
        
        return reward, feedback

    @staticmethod
    def grade_hard(action: AgentAction, ground_truth: Dict[str, Any]) -> Tuple[float, FeedbackDetail]:
        correct_category = ground_truth.get("category", "")
        correct_priority = ground_truth.get("priority", "")
        correct_route = ground_truth.get("route_to", "")
        fix_keywords = ground_truth.get("fix_keywords", [])
        
        category_match = action.category.lower() == correct_category.lower()
        priority_match = action.priority.lower() == correct_priority.lower()
        route_match = action.route_to.lower() == correct_route.lower()
        
        category_score = Grader._normalize_reward(0.2 if category_match else 0.0)
        priority_score = Grader._normalize_reward(0.15 if priority_match else 0.0)
        route_score = Grader._normalize_reward(0.15 if route_match else 0.0)
        
        fix_score, matched_keywords = Grader._score_fix_suggestion(
            action.fix_suggestion or "", fix_keywords
        )
        
        reward = Grader._normalize_reward(category_score + priority_score + route_score + fix_score)
        
        feedback = FeedbackDetail(
            category_correct=category_match,
            priority_correct=priority_match,
            route_correct=route_match,
            fix_keywords_matched=matched_keywords,
            fix_score=fix_score,
            category_score=category_score,
            priority_score=priority_score,
            route_score=route_score
        )
        
        return reward, feedback

    @staticmethod
    def _score_fix_suggestion(fix_text: str, keywords: List[str]) -> Tuple[float, List[str]]:
        if not keywords:
            return Grader._MIN_REWARD, []
        
        fix_lower = fix_text.lower()
        matched = []
        
        for keyword in keywords:
            if keyword.lower() in fix_lower:
                matched.append(keyword)
        
        if not matched:
            return Grader._MIN_REWARD, []
        
        match_ratio = len(matched) / len(keywords)
        score = Grader._normalize_reward(0.5 * match_ratio)
        
        return score, matched

    @staticmethod
    def grade(action: AgentAction, ground_truth: Dict[str, Any], difficulty: str) -> Tuple[float, FeedbackDetail]:
        if difficulty == "easy":
            return Grader.grade_easy(action, ground_truth)
        elif difficulty == "medium":
            return Grader.grade_medium(action, ground_truth)
        elif difficulty == "hard":
            return Grader.grade_hard(action, ground_truth)
        else:
            return Grader._normalize_reward(0.0), FeedbackDetail()
