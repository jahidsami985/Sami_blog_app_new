from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Post


class BlogWorkflowTests(TestCase):
    def setUp(self):
        self.author = User.objects.create_user(username='author', password='testpass123')
        self.other_user = User.objects.create_user(username='reader', password='testpass123')
        self.post = Post.objects.create(
            title='First Post',
            content='Hello from the blog.',
            author=self.author,
        )

    def test_home_page_lists_posts(self):
        response = self.client.get(reverse('post_list'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'First Post')
        self.assertContains(response, 'author')

    def test_post_detail_is_public(self):
        response = self.client.get(reverse('post_details', args=[self.post.id]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.post.title)
        self.assertContains(response, self.post.content)

    def test_login_required_to_create_post(self):
        response = self.client.get(reverse('post_create'))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response['Location'])

    def test_authenticated_user_can_create_post(self):
        self.client.login(username='author', password='testpass123')

        response = self.client.post(reverse('post_create'), {
            'title': 'Created Post',
            'content': 'Created content.',
        })

        post = Post.objects.get(title='Created Post')
        self.assertRedirects(response, reverse('post_details', args=[post.id]))
        self.assertEqual(post.author, self.author)

    def test_author_can_update_own_post(self):
        self.client.login(username='author', password='testpass123')

        response = self.client.post(reverse('post_update', args=[self.post.id]), {
            'title': 'Updated Post',
            'content': 'Updated content.',
        })

        self.post.refresh_from_db()
        self.assertRedirects(response, reverse('post_details', args=[self.post.id]))
        self.assertEqual(self.post.title, 'Updated Post')

    def test_other_user_cannot_update_post(self):
        self.client.login(username='reader', password='testpass123')

        response = self.client.post(reverse('post_update', args=[self.post.id]), {
            'title': 'Hacked Post',
            'content': 'Nope.',
        })

        self.post.refresh_from_db()
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.post.title, 'First Post')

    def test_author_can_delete_own_post(self):
        self.client.login(username='author', password='testpass123')

        response = self.client.post(reverse('post_delete', args=[self.post.id]))

        self.assertRedirects(response, reverse('post_list'))
        self.assertFalse(Post.objects.filter(id=self.post.id).exists())

    def test_other_user_cannot_delete_post(self):
        self.client.login(username='reader', password='testpass123')

        response = self.client.post(reverse('post_delete', args=[self.post.id]))

        self.assertEqual(response.status_code, 403)
        self.assertTrue(Post.objects.filter(id=self.post.id).exists())
