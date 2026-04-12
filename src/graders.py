from typing import Dict, List, Any, Tuple
from src.models import AgentAction, FeedbackDetail


class Grader:
    _EPS = 0.01

    @staticmethod
    def _open_interval(score: float) -> float:
        score = float(score)
        if score < Grader._EPS:
            return Grader._EPS
        if score > 1.0 - Grader._EPS:
            return 1.0 - Grader._EPS
        return score

    @staticmethod
    def _clamp_feedback(feedback: FeedbackDetail) -> FeedbackDetail:
        for field in ("fix_score", "category_score", "priority_score", "route_score"):
            val = getattr(feedback, field, None)
            if val is not None:
                setattr(feedback, field, Grader._open_interval(val))
        return feedback

    @staticmethod
    def grade_easy(action: AgentAction, ground_truth: Dict[str, Any]) -> Tuple[float, FeedbackDetail]:
        correct_category = ground_truth.get("category", "")

        action_category = (action.category or "").lower().strip()
        gt_category = correct_category.lower().strip()

        category_match = action_category == gt_category

        raw_reward = 1.0 if category_match else 0.0
        reward = Grader._open_interval(raw_reward)

        feedback = FeedbackDetail(
            category_correct=category_match,
            category_score=reward,
        )

        return reward, feedback

    @staticmethod
    def grade_medium(action: AgentAction, ground_truth: Dict[str, Any]) -> Tuple[float, FeedbackDetail]:
        correct_category = ground_truth.get("category", "")
        correct_priority = ground_truth.get("priority", "")
        correct_route = ground_truth.get("route_to", "")

        category_match = (action.category or "").lower().strip() == correct_category.lower().strip()
        priority_match = (action.priority or "").lower().strip() == correct_priority.lower().strip()
        route_match = (action.route_to or "").lower().strip() == correct_route.lower().strip()

        raw_category_score = 0.4 if category_match else 0.0
        raw_priority_score = 0.3 if priority_match else 0.0
        raw_route_score = 0.3 if route_match else 0.0

        raw_reward = raw_category_score + raw_priority_score + raw_route_score
        reward = Grader._open_interval(raw_reward)

        feedback = FeedbackDetail(
            category_correct=category_match,
            priority_correct=priority_match,
            route_correct=route_match,
            category_score=Grader._open_interval(raw_category_score),
            priority_score=Grader._open_interval(raw_priority_score),
            route_score=Grader._open_interval(raw_route_score),
        )

        return reward, feedback

    @staticmethod
    def grade_hard(action: AgentAction, ground_truth: Dict[str, Any]) -> Tuple[float, FeedbackDetail]:
        correct_category = ground_truth.get("category", "")
        correct_priority = ground_truth.get("priority", "")
        correct_route = ground_truth.get("route_to", "")
        fix_keywords = ground_truth.get("fix_keywords", [])

        category_match = (action.category or "").lower().strip() == correct_category.lower().strip()
        priority_match = (action.priority or "").lower().strip() == correct_priority.lower().strip()
        route_match = (action.route_to or "").lower().strip() == correct_route.lower().strip()

        raw_category_score = 0.2 if category_match else 0.0
        raw_priority_score = 0.15 if priority_match else 0.0
        raw_route_score = 0.15 if route_match else 0.0

        raw_fix_score, matched_keywords = Grader._score_fix_suggestion(
            action.fix_suggestion or "", fix_keywords
        )

        raw_reward = raw_category_score + raw_priority_score + raw_route_score + raw_fix_score
        reward = Grader._open_interval(raw_reward)

        feedback = FeedbackDetail(
            category_correct=category_match,
            priority_correct=priority_match,
            route_correct=route_match,
            fix_keywords_matched=matched_keywords,
            fix_score=Grader._open_interval(raw_fix_score),
            category_score=Grader._open_interval(raw_category_score),
            priority_score=Grader._open_interval(raw_priority_score),
            route_score=Grader._open_interval(raw_route_score),
        )

        return reward, feedback

    @staticmethod
    def _score_fix_suggestion(fix_text: str, keywords: List[str]) -> Tuple[float, List[str]]:
        if not keywords:
            return Grader._EPS, []

        fix_lower = fix_text.lower()
        matched = []

        for keyword in keywords:
            if keyword.lower() in fix_lower:
                matched.append(keyword)

        if not matched:
            return Grader._EPS, []

        match_ratio = len(matched) / len(keywords)
        score = 0.5 * match_ratio
        return Grader._open_interval(score), matched

    @staticmethod
    def grade(action: AgentAction, ground_truth: Dict[str, Any], difficulty: str) -> Tuple[float, FeedbackDetail]:
        if difficulty == "easy":
            reward, feedback = Grader.grade_easy(action, ground_truth)
        elif difficulty == "medium":
            reward, feedback = Grader.grade_medium(action, ground_truth)
        elif difficulty == "hard":
            reward, feedback = Grader.grade_hard(action, ground_truth)
        else:
            return Grader._EPS, FeedbackDetail()

        # Final safety net — guarantee reward and all feedback scores are in (0, 1)
        reward = Grader._open_interval(reward)
        feedback = Grader._clamp_feedback(feedback)
        return reward, feedback