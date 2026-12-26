import unittest

from config import MINIMUM_MATCH_SCORE
from engine.job_matcher import (
    calculate_match_score,
    contains_skill,
    get_match_category,
    normalize_text,
)


class JobMatcherTests(unittest.TestCase):

    def assert_relevant(self, title, description="", skills=""):
        score = calculate_match_score(title, description, skills)
        self.assertGreaterEqual(
            score,
            MINIMUM_MATCH_SCORE,
            msg=f"Expected relevant job: {title!r} (score={score})",
        )
        self.assertIn(
            get_match_category(score),
            ("Good Match", "Strong Match"),
        )
        return score

    def assert_rejected(self, title, description="", skills=""):
        score = calculate_match_score(title, description, skills)
        self.assertEqual(
            score,
            0,
            msg=f"Expected rejected job: {title!r} (score={score})",
        )
        self.assertLess(score, MINIMUM_MATCH_SCORE)
        self.assertEqual(get_match_category(score), "Not Relevant")
        return score

    def test_php_laravel_developer_is_relevant(self):
        score = self.assert_relevant(
            "PHP Laravel Developer",
            "Build PHP and Laravel applications.",
            "PHP, Laravel, MySQL",
        )
        self.assertEqual(score, 100)
        self.assertEqual(get_match_category(score), "Strong Match")

    def test_mid_level_laravel_with_mysql_and_rest_api_is_relevant(self):
        score = self.assert_relevant(
            "Mid-Level Laravel Developer",
            "Develop Laravel APIs with MySQL and REST API.",
            "MySQL, REST API",
        )
        self.assertEqual(score, 85)
        self.assertEqual(get_match_category(score), "Strong Match")

    def test_react_developer_is_relevant(self):
        score = self.assert_relevant(
            "React Developer",
            "Frontend development with React.",
            "React, JavaScript",
        )
        self.assertEqual(score, 75)
        self.assertEqual(get_match_category(score), "Good Match")

    def test_nextjs_developer_is_relevant(self):
        score = self.assert_relevant(
            "Next.js Developer",
            "Build server-rendered applications.",
            "Next.js, JavaScript",
        )
        self.assertEqual(score, 75)
        self.assertEqual(get_match_category(score), "Good Match")

    def test_nodejs_backend_developer_is_relevant(self):
        score = self.assert_relevant(
            "Node.js Backend Developer",
            "Build backend services.",
            "Node.js, MySQL",
        )
        self.assertEqual(score, 75)
        self.assertEqual(get_match_category(score), "Good Match")

    def test_nodejs_with_expressjs_developer_is_relevant(self):
        score = self.assert_relevant(
            "Node.js + Express.js Developer",
            "Build REST APIs.",
            "Node.js, Express.js, REST API",
        )
        self.assertEqual(score, 90)
        self.assertEqual(get_match_category(score), "Strong Match")

    def test_java_only_developer_roles_are_rejected(self):
        cases = [
            (
                "Java Spring Backend Developer",
                "Java and Spring Boot backend.",
                "Java, Spring Boot, MySQL, REST API",
            ),
            (
                "Backend Engineer- Java",
                "",
                "Core Java, Spring, MySQL, REST",
            ),
            (
                "Senior Java Backend Engineer , CPaaS Platform",
                "",
                "Core Java, Spring, MySQL, REST",
            ),
        ]
        for title, description, skills in cases:
            with self.subTest(title=title):
                self.assert_rejected(title, description, skills)

    def test_qa_roles_are_rejected(self):
        cases = [
            ("QA Automation Engineer", "Automation testing.", "Selenium, Java"),
            (
                "QA Engg - Backend Automation",
                "",
                "SQL Server, Core Java, Automation",
            ),
        ]
        for title, description, skills in cases:
            with self.subTest(title=title):
                self.assert_rejected(title, description, skills)

    def test_wordpress_only_developer_is_rejected(self):
        self.assert_rejected(
            "WordPress Developer",
            "WordPress theme and plugin development with PHP.",
            "WordPress, PHP, MySQL",
        )

    def test_sales_role_is_rejected(self):
        self.assert_rejected(
            "Sales Executive",
            "Sell software products to clients.",
            "CRM, Communication",
        )

    def test_technical_support_role_is_rejected(self):
        self.assert_rejected(
            "Technical Support Engineer",
            "Help customers resolve technical issues.",
            "Customer Service, Troubleshooting",
        )

    def test_management_roles_are_rejected(self):
        cases = [
            ("Engineering Manager", "", "PHP, Laravel, React"),
            ("Full Stack Manager", "", "Node Dot Js, ReactJS, Core Java"),
            ("Laravel Team Lead", "", "PHP, Laravel, MySQL"),
        ]
        for title, description, skills in cases:
            with self.subTest(title=title):
                self.assert_rejected(title, description, skills)

    def test_empty_title_and_description_are_safely_handled(self):
        score = calculate_match_score("", "", "")
        self.assertEqual(score, 0)
        self.assertEqual(get_match_category(score), "Not Relevant")
        self.assertEqual(calculate_match_score(None, None, None), 0)

    def test_missing_skills_is_safely_handled(self):
        score = calculate_match_score(
            "Laravel Developer",
            "Laravel and MySQL role.",
        )
        self.assertEqual(score, 75)
        self.assertGreaterEqual(score, MINIMUM_MATCH_SCORE)

        react_score = calculate_match_score("React Developer")
        self.assertEqual(react_score, 70)
        self.assertEqual(get_match_category(react_score), "Good Match")

    def test_technology_aliases_are_normalized(self):
        normalized = normalize_text(
            "ReactJS, NodeJS, ExpressJS, NextJS, React.js, "
            "Node JS, Express JS, Next JS, Node Dot Js"
        )
        self.assertEqual(
            normalized,
            "react, node.js, express.js, next.js, react, "
            "node.js, express.js, next.js, node.js",
        )
        self.assertEqual(normalize_text("Express Developer"), "express.js developer")
        self.assertEqual(normalize_text("Node.js Developer"), "node.js developer")
        self.assertTrue(contains_skill("ExpressJS Developer", "express.js"))
        self.assertTrue(contains_skill("NodeJS Developer", "node.js"))
        self.assertTrue(contains_skill("ReactJS Developer", "react"))

        alias_titles = [
            "ReactJS Developer",
            "NodeJS Developer",
            "ExpressJS Developer",
            "NextJS Developer",
            "React.js Developer",
            "Node JS Developer",
            "Express JS Developer",
            "Next JS Developer",
        ]
        for title in alias_titles:
            with self.subTest(title=title):
                score = self.assert_relevant(title)
                self.assertEqual(score, 70)
                self.assertEqual(get_match_category(score), "Good Match")

    def test_single_primary_technologies_are_relevant(self):
        self.assertEqual(calculate_match_score("PHP Developer"), 75)
        self.assertEqual(calculate_match_score("Laravel Developer"), 75)

    def test_generic_words_without_target_technology_are_rejected(self):
        generic_titles = [
            "Software Developer",
            "Backend Developer",
            "Full Stack Developer",
            "Web Developer",
        ]
        for title in generic_titles:
            with self.subTest(title=title):
                self.assert_rejected(
                    title,
                    "We build software and backend services.",
                    "MySQL, JavaScript, Redis, REST API",
                )

    def test_full_stack_role_not_rejected_by_description_technologies(self):
        score = self.assert_relevant(
            "Laravel Full Stack Developer",
            "Laravel and PHP role. Java, Spring, QA processes and "
            "coordination with management are a plus.",
            "PHP, Laravel, MySQL",
        )
        self.assertEqual(score, 100)
        self.assertEqual(get_match_category(score), "Strong Match")

    def test_senior_web_developer_with_unrelated_skills_is_rejected(self):
        self.assert_rejected(
            "Senior Web Developer",
            "",
            "Wordpress, CRM, Marketing, MySql, CSS, Javascript, AWS Developer",
        )

    def test_keyword_boundaries_prevent_false_exclusions(self):
        score = self.assert_relevant(
            "Laravel Developer (Qatar)",
            "",
            "PHP, Laravel",
        )
        self.assertEqual(score, 100)


if __name__ == "__main__":
    unittest.main()
