from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from materials.models import Course, Lesson, Subscription

User = get_user_model()


class MaterialsAPITestCase(APITestCase):
    def setUp(self):
        super().setUp()

        self.owner = User.objects.create_user(
            email="owner@example.com",
            password="password123",
        )
        self.other_user = User.objects.create_user(
            email="other@example.com",
            password="password123",
        )
        self.moderator = User.objects.create_user(
            email="moderator@example.com",
            password="password123",
        )
        moderators, _ = Group.objects.get_or_create(name="moderators")
        self.moderator.groups.add(moderators)

        self.course = Course.objects.create(
            title="Курс владельца",
            description="Описание курса",
            owner=self.owner,
        )
        self.other_course = Course.objects.create(
            title="Чужой курс",
            description="Описание чужого курса",
            owner=self.other_user,
        )
        self.lesson = Lesson.objects.create(
            course=self.course,
            title="Урок владельца",
            description="Описание урока",
            video_url="https://www.youtube.com/watch?v=test",
            owner=self.owner,
        )
        self.other_lesson = Lesson.objects.create(
            course=self.other_course,
            title="Чужой урок",
            description="Описание чужого урока",
            video_url="https://www.youtube.com/watch?v=test",
            owner=self.other_user,
        )
        self.lesson_data = {
            "course": self.course.id,
            "title": "Новый урок",
            "description": "Описание нового урока",
            "video_url": "https://www.youtube.com/watch?v=new",
        }

    def test_lesson_list_access(self):
        self.client.force_authenticate(user=None)
        response = self.client.get(reverse("lesson-list"))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.force_authenticate(user=self.other_user)
        response = self.client.get(reverse("lesson-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["id"], self.other_lesson.id)

        self.client.force_authenticate(user=self.moderator)
        response = self.client.get(reverse("lesson-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 2)

        self.client.force_authenticate(user=self.owner)
        response = self.client.get(reverse("lesson-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["id"], self.lesson.id)

    def test_lesson_create_with_valid_youtube_url(self):
        self.client.force_authenticate(user=self.owner)
        response = self.client.post(
            reverse("lesson-list"),
            self.lesson_data,
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["owner"], self.owner.id)
        self.assertEqual(
            response.data["video_url"],
            self.lesson_data["video_url"],
        )

    def test_lesson_create_with_invalid_url(self):
        payload = {
            **self.lesson_data,
            "video_url": "https://example.com/video",
        }
        self.client.force_authenticate(user=self.owner)
        response = self.client.post(
            reverse("lesson-list"),
            payload,
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue("video_url" in response.data)
        self.assertTrue("youtube.com" in str(response.data["video_url"]))

    def test_lesson_create_access(self):
        self.client.force_authenticate(user=None)
        response = self.client.post(
            reverse("lesson-list"),
            self.lesson_data,
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.force_authenticate(user=self.moderator)
        response = self.client.post(
            reverse("lesson-list"),
            self.lesson_data,
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.other_user)
        response = self.client.post(
            reverse("lesson-list"),
            self.lesson_data,
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["owner"], self.other_user.id)

    def test_lesson_retrieve_access(self):
        url = reverse("lesson-detail", args=[self.lesson.id])

        self.client.force_authenticate(user=None)
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.force_authenticate(user=self.other_user)
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.moderator)
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.client.force_authenticate(user=self.owner)
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_lesson_update_with_invalid_url(self):
        self.client.force_authenticate(user=self.owner)
        response = self.client.patch(
            reverse("lesson-detail", args=[self.lesson.id]),
            {"video_url": "https://example.com/video"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue("video_url" in response.data)

    def test_lesson_update_access(self):
        url = reverse("lesson-detail", args=[self.lesson.id])

        self.client.force_authenticate(user=None)
        response = self.client.patch(
            url,
            {"title": "Обновлённый урок"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.force_authenticate(user=self.other_user)
        response = self.client.patch(
            url,
            {"title": "Обновлённый урок"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.moderator)
        response = self.client.patch(
            url,
            {"title": "Обновлённый урок"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.client.force_authenticate(user=self.owner)
        response = self.client.patch(
            url,
            {"title": "Обновлённый урок"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_lesson_delete_access(self):
        url = reverse("lesson-detail", args=[self.lesson.id])

        self.client.force_authenticate(user=None)
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.force_authenticate(user=self.other_user)
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.moderator)
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.owner)
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_subscription_toggle(self):
        self.client.force_authenticate(user=self.owner)
        course_url = reverse("courses-detail", args=[self.course.id])
        subscribe_url = reverse("subscribe")

        response = self.client.get(course_url)
        self.assertFalse(response.data["is_subscribed"])

        response = self.client.post(
            subscribe_url,
            {"course_id": self.course.id},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["message"], "подписка добавлена")
        self.assertTrue(
            Subscription.objects.filter(
                user=self.owner,
                course=self.course,
            ).exists()
        )

        response = self.client.get(course_url)
        self.assertTrue(response.data["is_subscribed"])

        response = self.client.post(
            subscribe_url,
            {"course_id": self.course.id},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["message"], "подписка удалена")
        self.assertFalse(
            Subscription.objects.filter(
                user=self.owner,
                course=self.course,
            ).exists()
        )

        response = self.client.get(course_url)
        self.assertFalse(response.data["is_subscribed"])

    def test_subscription_requires_authentication(self):
        self.client.force_authenticate(user=None)
        response = self.client.post(
            reverse("subscribe"),
            {"course_id": self.course.id},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_subscription_unknown_course(self):
        self.client.force_authenticate(user=self.owner)
        response = self.client.post(
            reverse("subscribe"),
            {"course_id": 999999},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
