import json
import os
import unittest
from unittest.mock import patch

import nlp_service


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self.payload = payload
        self.status_code = status_code

    def json(self):
        return self.payload


class NLPServiceTests(unittest.TestCase):
    def setUp(self):
        nlp_service.clear_analysis_cache()

    def _api_response(self, result, model="openrouter/test-free"):
        return FakeResponse({
            "model": model,
            "choices": [{
                "message": {"content": json.dumps(result, ensure_ascii=False)},
                "finish_reason": "stop",
            }],
        })

    @patch.dict(os.environ, {"OPENROUTER_API_KEY": "test-key"})
    @patch("nlp_service.http_session.post")
    def test_russian_text_returns_entities_keywords_and_summary(self, post):
        post.return_value = self._api_response({
            "sentiment": "Положительная",
            "sentiment_score": 0.7,
            "summary": "Компания открыла новый офис.",
            "explanation": "В тексте присутствует положительная оценка проекта.",
            "keywords": ["компания", "новый офис", "проект"],
            "entities": [{"name": "Яндекс", "type": "Организация"}],
        })
        result = nlp_service.analyze_text("Яндекс открыл новый офис.", "ru")
        self.assertEqual(result["sentiment_label"], "Положительная")
        self.assertEqual(result["entities"][0]["name"], "Яндекс")
        self.assertEqual(len(result["keywords"]), 3)
        self.assertEqual(post.call_count, 1)

    @patch.dict(os.environ, {"OPENROUTER_API_KEY": "test-key"})
    @patch("nlp_service.http_session.post")
    def test_english_negative_sentiment(self, post):
        post.return_value = self._api_response({
            "sentiment": "negative",
            "sentiment_score": -0.8,
            "summary": "The user is unhappy with the service.",
            "explanation": "The text contains complaints and negative evaluations.",
            "keywords": ["slow service", "errors"],
            "entities": [],
        })
        result = nlp_service.analyze_text("The service is slow and unreliable.", "en")
        self.assertEqual(result["sentiment_label"], "Отрицательная")
        self.assertAlmostEqual(result["sentiment_score"], -0.8)

    @patch.dict(os.environ, {"OPENROUTER_API_KEY": "test-key"})
    @patch("nlp_service.http_session.post")
    def test_positive_score_is_limited_to_expected_range(self, post):
        post.return_value = self._api_response({
            "sentiment": "positive",
            "sentiment_score": 4,
            "summary": "Положительный текст.",
            "explanation": "Положительная оценка.",
            "keywords": [],
            "entities": [],
        })
        result = nlp_service.analyze_text("Отличный результат.", "ru")
        self.assertEqual(result["sentiment_score"], 1.0)

    @patch.dict(os.environ, {"OPENROUTER_API_KEY": "test-key"})
    @patch("nlp_service.http_session.post")
    def test_json_code_fence_is_supported(self, post):
        post.return_value = FakeResponse({
            "model": "openrouter/test-free",
            "choices": [{"message": {"content": '```json\n{"sentiment":"neutral","sentiment_score":0,"summary":"Нейтрально","keywords":[],"entities":[]}\n```'}}],
        })
        result = nlp_service.analyze_text("Обычное сообщение.", "ru")
        self.assertEqual(result["sentiment_label"], "Нейтральная")

    @patch.dict(os.environ, {}, clear=True)
    def test_missing_api_key_returns_clear_error(self):
        with self.assertRaisesRegex(nlp_service.NLPServiceError, "OPENROUTER_API_KEY"):
            nlp_service.analyze_text("Тестовый текст", "ru")

    @patch.dict(os.environ, {"OPENROUTER_API_KEY": "test-key"})
    @patch("nlp_service.http_session.post")
    def test_rate_limit_has_readable_message(self, post):
        post.return_value = FakeResponse({"error": {"message": "Rate limit reached"}}, 429)
        with self.assertRaisesRegex(nlp_service.NLPServiceError, "лимит бесплатных запросов"):
            nlp_service.analyze_text("Тест", "ru")

    @patch.dict(os.environ, {
        "OPENROUTER_API_KEY": "test-key",
        "OPENROUTER_SITE_NAME": "Учебное Flask приложение",
    })
    @patch("nlp_service.http_session.post")
    def test_non_ascii_site_name_is_removed_from_http_headers(self, post):
        post.return_value = self._api_response({
            "sentiment": "neutral",
            "sentiment_score": 0,
            "summary": "Тест.",
            "explanation": "Нейтральный текст.",
            "keywords": [],
            "entities": [],
        })
        nlp_service.analyze_text("Проверка заголовков.", "ru")
        headers = post.call_args.kwargs["headers"]
        self.assertTrue(all(value.isascii() for value in headers.values()))
        self.assertEqual(headers["X-Title"], "Flask")

    @patch.dict(os.environ, {"OPENROUTER_API_KEY": "неверный ключ"})
    @patch("nlp_service.http_session.post")
    def test_non_ascii_api_key_returns_clear_error(self, post):
        with self.assertRaisesRegex(nlp_service.NLPServiceError, "недопустимые символы"):
            nlp_service.analyze_text("Тестовый текст", "ru")
        post.assert_not_called()

    @patch.dict(os.environ, {"OPENROUTER_API_KEY": "test-key"})
    @patch("nlp_service.http_session.post")
    def test_identical_text_uses_cached_result(self, post):
        post.return_value = self._api_response({
            "sentiment": "positive",
            "sentiment_score": 0.6,
            "summary": "Результат кеширования.",
            "explanation": "Положительная оценка.",
            "keywords": ["кеш"],
            "entities": [],
        })
        first = nlp_service.analyze_text("Одинаковый текст для кеширования.", "ru")
        second = nlp_service.analyze_text("Одинаковый текст для кеширования.", "ru")
        first["keywords"].append("изменение")
        self.assertEqual(post.call_count, 1)
        self.assertEqual(second["keywords"], ["кеш"])
        self.assertEqual(nlp_service.get_analysis_cache_info()["hits"], 1)

    @patch.dict(os.environ, {"OPENROUTER_API_KEY": "test-key"})
    @patch("nlp_service.http_session.post")
    def test_cache_is_separate_for_different_texts(self, post):
        post.return_value = self._api_response({
            "sentiment": "neutral",
            "sentiment_score": 0,
            "summary": "Нейтрально.",
            "explanation": "Нейтральная оценка.",
            "keywords": [],
            "entities": [],
        })
        nlp_service.analyze_text("Первый текст.", "ru")
        nlp_service.analyze_text("Второй текст.", "ru")
        self.assertEqual(post.call_count, 2)


if __name__ == "__main__":
    unittest.main()
