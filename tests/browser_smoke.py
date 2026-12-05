from contextlib import suppress
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import parse_qs, urlsplit
from unittest import TestCase, main

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
CAMPAIGNS = ('ampliaciones', 'construcciones', 'remodelaciones', 'terrazas')


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def copyfile(self, source, outputfile):
        with suppress(ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
            super().copyfile(source, outputfile)


class StaticSiteTests(TestCase):
    @classmethod
    def setUpClass(cls):
        server = ThreadingHTTPServer(('127.0.0.1', 0), partial(QuietHandler, directory=ROOT))
        cls.addClassCleanup(server.server_close)
        Thread(target=server.serve_forever, daemon=True).start()
        cls.addClassCleanup(server.shutdown)
        cls.base_url = f'http://127.0.0.1:{server.server_port}'

        playwright = sync_playwright().start()
        cls.addClassCleanup(playwright.stop)
        cls.browser = playwright.chromium.launch(channel='chrome')
        cls.addClassCleanup(cls.browser.close)

    def page(self, width=390):
        page = self.browser.new_page(viewport={'width': width, 'height': 900}, reduced_motion='reduce')
        self.addCleanup(page.close)
        page.route('https://wa.me/**', lambda route: route.fulfill(body='Prueba local'))
        return page

    def test_quote_rejects_whitespace_and_preserves_message(self):
        page = self.page()
        page.goto(f'{self.base_url}/cotiza/')
        form = page.locator('form')
        name, email, message = (form.locator(f'[name={key}]') for key in ('firstname', 'email', 'message'))
        name.fill('   ')
        email.fill('prueba@example.com')
        message.fill('   ')

        form.locator('[type=submit]').click()
        self.assertTrue(name.evaluate('(field) => field.validity.customError'))
        name.fill('Cliente de prueba')
        form.locator('[type=submit]').click()
        self.assertTrue(message.evaluate('(field) => field.validity.customError'))
        expect(page).to_have_url(f'{self.base_url}/cotiza/')

        message.fill('Quiero cotizar una ampliación.')
        form.locator('[type=submit]').click()
        page.wait_for_url('https://wa.me/**')
        query = parse_qs(urlsplit(page.url).query)
        self.assertEqual(set(query), {'text'})
        self.assertIn('Nombre: Cliente de prueba', query['text'][0])
        self.assertIn('Quiero cotizar una ampliación.', query['text'][0])

    def test_campaign_quote_includes_phone_with_optional_message_omitted(self):
        page = self.page()
        page.goto(f'{self.base_url}/landing/ampliaciones/#closing')
        form = page.locator('#closing form')
        form.locator('[name=name]').fill('Cliente de prueba')
        form.locator('[name=email]').fill('prueba@example.com')
        form.locator('[name=phone]').fill('+56 9 1234 5678')
        form.locator('[type=submit]').click()
        page.wait_for_url('https://wa.me/**')
        message = parse_qs(urlsplit(page.url).query)['text'][0]
        self.assertTrue(message.endswith('Teléfono: +56 9 1234 5678'))

    def test_contact_link_works_if_script_fails_to_load(self):
        page = self.page(width=1440)
        page.route('**/assets/site.js', lambda route: route.abort())
        for path in ('/cotiza/', *(f'/landing/{name}/' for name in CAMPAIGNS)):
            with self.subTest(path=path):
                page.goto(self.base_url + path)
                for form in page.locator('[data-quote-form]').all():
                    expect(form).to_be_hidden()
                    fallback = form.locator('xpath=following-sibling::*[1]')
                    expect(fallback).to_be_visible()
                    expect(fallback).to_have_attribute('href', 'https://wa.me/56964904389')
        page.goto(f'{self.base_url}/cotiza/')
        page.get_by_role('link', name='Contactar a Clarosur por WhatsApp').click()
        page.wait_for_url('https://wa.me/**')
        self.assertEqual(urlsplit(page.url).query, '')

    def test_gallery_photo_fits_and_controls_change_it(self):
        for width in (320, 390, 1440):
            with self.subTest(width=width):
                page = self.page(width)
                page.goto(f'{self.base_url}/landing/construcciones/')
                photo = page.locator('[data-gallery-image]').first
                height, frame_height, fit = photo.evaluate(
                    '(img) => [img.clientHeight, img.parentElement.clientHeight, getComputedStyle(img).objectFit]'
                )
                self.assertEqual((height, fit), (frame_height, 'contain'))
                first_photo = photo.get_attribute('src')
                page.get_by_role('button', name='Foto siguiente').first.click()
                self.assertNotEqual(photo.get_attribute('src'), first_photo)
                self.assertGreater(photo.evaluate('(img) => img.decode().then(() => img.naturalWidth)'), 0)
                page.get_by_role('button', name='Foto anterior').first.click()
                expect(photo).to_have_attribute('src', first_photo)

    def test_campaign_contact_name_and_keyboard_focus(self):
        page = self.page()
        for name in CAMPAIGNS:
            with self.subTest(campaign=name):
                page.goto(f'{self.base_url}/landing/{name}/')
                expect(page.locator('.whatsapp-float')).to_have_accessible_name('Contactar a Clarosur por WhatsApp')
                dot = page.get_by_role('button', name='Ir a la reseña 2')
                dot.focus()
                expect(dot).to_have_css('outline-style', 'solid')
                dot.press('Enter')
                expect(dot).to_have_attribute('aria-current', 'true')


if __name__ == '__main__':
    main()
