from contextlib import suppress
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import unquote, urlsplit
from unittest import TestCase, main
from xml.etree import ElementTree

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
CAMPAIGNS = ('ampliaciones', 'construcciones', 'remodelaciones', 'terrazas')
CAMPAIGN_MAIL_URL = 'https://api.emailjs.com/api/v1.0/email/send'
CONTACT_RECIPIENT = 'obras@clarosur.cl'
CONTACT_TEMPLATE = 'template_tjnet8s'
GTM_URL = 'https://www.googletagmanager.com/gtm.js?id=GTM-PFK27GSR'
GA_URL = 'https://www.googletagmanager.com/gtag/js?id=G-5Z5NEBQM4L'
CLARITY_URL = 'https://www.clarity.ms/tag/zp5abiozdv'
GTM_FALLBACK_URL = 'https://www.googletagmanager.com/ns.html?id=GTM-PFK27GSR'
QUOTE_SUCCESS_EVENT = {'event': 'quote_submission_success'}


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def copyfile(self, source, outputfile):
        with suppress(ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
            super().copyfile(source, outputfile)


def swipe(page, x, y, dx, dy):
    touch = page.context.new_cdp_session(page)
    touch.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x, 'y': y}]})
    for step in range(1, 11):
        touch.send('Input.dispatchTouchEvent', {
            'type': 'touchMove',
            'touchPoints': [{'x': round(x + dx * step / 10), 'y': round(y + dy * step / 10)}],
        })
    touch.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
    touch.detach()


def serve_replica(route):
    path = ROOT / unquote(urlsplit(route.request.url).path).lstrip('/')
    if path.is_dir():
        path /= 'index.html'
    if path.is_file():
        route.fulfill(path=path)
    else:
        route.fulfill(status=404)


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

    def page(self, width=390, reduced_motion='reduce', **options):
        page = self.browser.new_page(
            viewport={'width': width, 'height': 900}, reduced_motion=reduced_motion, **options
        )
        self.addCleanup(page.close)
        page.route('https://wa.me/**', lambda route: route.fulfill(body='Prueba local'))
        page.route(CAMPAIGN_MAIL_URL, lambda route: route.abort())
        page.route('https://www.googletagmanager.com/**', lambda route: route.abort())
        page.route('https://www.clarity.ms/**', lambda route: route.abort())
        return page

    def test_quote_rejects_whitespace_and_uses_the_original_template(self):
        page = self.page()
        deliveries = []

        def email(route):
            deliveries.append(route.request.post_data_json)
            route.fulfill(status=200, body='OK', headers={'Access-Control-Allow-Origin': '*'})

        page.route(CAMPAIGN_MAIL_URL, email)
        page.goto(f'{self.base_url}/cotiza/')
        form = page.locator('form')
        name, visitor_email, message = (form.locator(f'[name={key}]') for key in ('name', 'email', 'message'))
        name.fill('   ')
        visitor_email.fill('prueba@example.com')
        message.fill('   ')

        form.locator('[type=submit]').click()
        expect(name).to_have_attribute('aria-invalid', 'true')
        name.fill('Cliente de prueba')
        form.locator('[type=submit]').click()
        expect(message).to_have_attribute('aria-invalid', 'true')
        expect(page).to_have_url(f'{self.base_url}/cotiza/')
        self.assertFalse(deliveries)

        message.fill('Quiero cotizar una ampliación.')
        visitor_email.fill('prueba@-example.com')
        form.locator('[type=submit]').click()
        expect(visitor_email).to_have_attribute('aria-invalid', 'true')
        self.assertFalse(deliveries)

        visitor_email.fill('prueba@example.com')
        form.locator('[type=submit]').click()
        expect(page.locator('.quote-status')).to_have_text('¡Gracias! Te contactaremos pronto.')
        self.assertEqual(page.evaluate('window.dataLayer'), [QUOTE_SUCCESS_EVENT])
        self.assertEqual(len(deliveries), 1)
        self.assertEqual(deliveries[0]['template_id'], CONTACT_TEMPLATE)
        params = deliveries[0]['template_params']
        self.assertEqual(params['to_email'], 'prueba@example.com')
        self.assertEqual(params['reply_to'], 'prueba@example.com')
        self.assertEqual(params['from_name'], 'Cliente de prueba')
        self.assertEqual(params['to_name'], 'Cliente de prueba')
        self.assertEqual(params['to_phone'], '')
        self.assertIn('Nombre: Cliente de prueba', params['message'])
        self.assertIn('Quiero cotizar una ampliación.', params['message'])
        expect(page).to_have_url(f'{self.base_url}/cotiza/')

    def test_all_public_routes_load_the_original_container_once(self):
        page = self.page()
        page.route('https://www.clarosur.cl/**', serve_replica)
        loads = []

        def load_container(route):
            loads.append(route.request.url)
            route.fulfill(content_type='application/javascript', body='window.containerTestLoaded = true;')

        page.route(GTM_URL, load_container)
        page.route(GA_URL, lambda route: route.fulfill(content_type='application/javascript', body=''))
        page.route(CLARITY_URL, lambda route: route.fulfill(content_type='application/javascript', body=''))
        sitemap = ElementTree.parse(ROOT / 'sitemap.xml')
        indexed_urls = [entry.text for entry in sitemap.findall('.//{*}loc')]
        campaign_urls = [f'https://www.clarosur.cl/landing/{name}/' for name in CAMPAIGNS]
        self.assertTrue(set(indexed_urls).isdisjoint(campaign_urls))
        for url in indexed_urls + campaign_urls:
            with self.subTest(url=url):
                loads.clear()
                page.goto(url)
                robots = page.locator('head meta[name="robots"]')
                if url in campaign_urls:
                    expect(robots).to_have_count(1)
                    self.assertIn('noindex', robots.get_attribute('content').lower())
                self.assertEqual(loads, [GTM_URL])
                self.assertTrue(page.evaluate('window.containerTestLoaded'))
                self.assertEqual(page.evaluate('window.dataLayer[0].event'), 'gtm.js')
                self.assertEqual(page.evaluate("Array.from(window.dataLayer[2])"), ['config', 'G-5Z5NEBQM4L'])
                expect(page.locator(f'script[src="{GA_URL}"]')).to_have_count(1)
                expect(page.locator(f'script[src="{CLARITY_URL}"]')).to_have_count(1)

    def test_production_contact_events_and_confirmed_quote(self):
        page = self.page()
        page.route('https://www.clarosur.cl/**', serve_replica)
        page.route(GA_URL, lambda route: route.fulfill(content_type='application/javascript', body=''))
        page.route(CLARITY_URL, lambda route: route.fulfill(content_type='application/javascript', body=''))
        page.route(CAMPAIGN_MAIL_URL, lambda route: route.fulfill(
            status=200, body='OK', headers={'Access-Control-Allow-Origin': '*'}
        ))
        page.goto('https://www.clarosur.cl/landing/ampliaciones/')
        page.evaluate("document.addEventListener('click', e => { if (e.target.closest('a')) e.preventDefault(); })")
        page.locator('a[href^="tel:"]:visible').first.click()
        page.locator('a[href^="https://wa.me/"]:visible').first.click()
        form = page.locator('#closing form')
        form.locator('[name=name]').fill('Cliente de prueba')
        form.locator('[name=email]').fill('prueba@example.com')
        form.locator('[name=phone]').fill('+56912345678')
        form.locator('[type=submit]').click()
        expect(page.locator('#closing [role=status]')).to_have_text('¡Gracias! Te contactaremos pronto.')
        events = page.evaluate("window.dataLayer.filter(x => x[0] === 'event').map(x => Array.from(x))")
        self.assertEqual(events, [
            ['event', 'contact', {'method': 'phone'}],
            ['event', 'contact', {'method': 'whatsapp'}],
            ['event', 'generate_lead', {'method': 'form'}],
        ])
        self.assertEqual(page.evaluate("window.dataLayer.filter(x => x.event === 'quote_submission_success').length"), 1)
        page.route(CAMPAIGN_MAIL_URL, lambda route: route.fulfill(
            status=500, body='Error', headers={'Access-Control-Allow-Origin': '*'}
        ))
        form.locator('[name=name]').fill('Cliente de prueba')
        form.locator('[name=email]').fill('prueba@example.com')
        form.locator('[name=phone]').fill('+56912345678')
        form.locator('[type=submit]').click()
        expect(page.locator('#closing [role=status]')).to_contain_text('error')
        self.assertEqual(page.evaluate("window.dataLayer.filter(x => x[0] === 'event' && x[1] === 'generate_lead').length"), 1)

        page.goto('https://www.clarosur.cl/')
        page.evaluate("document.addEventListener('click', e => { if (e.target.closest('a')) e.preventDefault(); })")
        page.locator('a[href^="https://api.whatsapp.com/"]:visible').first.click()
        self.assertEqual(page.evaluate("Array.from(window.dataLayer.find(x => x[1] === 'contact'))"),
                         ['event', 'contact', {'method': 'whatsapp'}])

    def test_local_preview_does_not_load_tag_manager(self):
        page = self.page()
        loads = []

        def block_container(route):
            loads.append(route.request.url)
            route.abort()

        page.route('https://www.googletagmanager.com/**', block_container)
        page.goto(f'{self.base_url}/landing/ampliaciones/')
        expect(page.locator('script[src$="/tracking.js"]')).to_have_count(1)
        self.assertEqual(loads, [])
        self.assertTrue(page.evaluate('window.dataLayer === undefined'))

    def test_production_without_javascript_keeps_the_original_container_iframe(self):
        page = self.page(java_script_enabled=False)
        page.route('https://www.clarosur.cl/**', serve_replica)
        page.route(GTM_FALLBACK_URL, lambda route: route.fulfill(body='Contenedor simulado'))
        with page.expect_request(GTM_FALLBACK_URL):
            page.goto('https://www.clarosur.cl/landing/ampliaciones/')

    def test_campaign_quote_uses_the_original_template_and_shows_confirmation(self):
        page = self.page()
        requests = []

        def email(route):
            requests.append(route.request.post_data_json)
            route.fulfill(status=200, body='OK', headers={'Access-Control-Allow-Origin': '*'})

        page.route(CAMPAIGN_MAIL_URL, email)
        page.goto(f'{self.base_url}/landing/ampliaciones/?utm_source=prueba&token=valor-de-prueba#closing')
        form = page.locator('#closing form')
        button = form.get_by_role('button', name='Quiero transformar mi espacio')
        button.click()
        expect(form.locator('#email-error-2')).to_have_text('Por favor ingresa tu email')
        self.assertFalse(requests)
        self.assertIsNone(page.evaluate('window.dataLayer'))
        form.locator('[name=name]').fill('Cliente de prueba')
        form.locator('[name=email]').fill('prueba@example.com')
        form.locator('[name=phone]').fill('+56912345678')
        button.evaluate("""button => {
            const distance = button.getBoundingClientRect().bottom - window.innerHeight + 2;
            window.scrollBy({top: distance, behavior: 'instant'});
        }""")
        button.click()
        status = page.locator('#closing [role=status]')
        expect(status).to_have_text('¡Gracias! Te contactaremos pronto.')
        expect(status).not_to_be_in_viewport()
        self.assertEqual(page.evaluate('window.dataLayer'), [QUOTE_SUCCESS_EVENT])
        self.assertEqual(len(requests), 1)
        self.assertEqual(requests[0]['template_id'], CONTACT_TEMPLATE)
        params = requests[0]['template_params']
        self.assertEqual(params['to_email'], 'prueba@example.com')
        self.assertEqual(params['reply_to'], 'prueba@example.com')
        self.assertEqual(params['from_name'], 'Cliente de prueba')
        self.assertEqual(params['to_name'], 'Cliente de prueba')
        self.assertEqual(params['to_phone'], '+56912345678')
        self.assertIn('Teléfono: +56912345678', params['message'])
        self.assertIn('/landing/ampliaciones?utm_source=prueba', params['message'])
        self.assertNotIn('token=valor-de-prueba', params['message'])
        expect(form.locator('[name=name]')).to_have_value('')

        status.scroll_into_view_if_needed()
        expect(status).to_be_in_viewport(ratio=0.5)
        page.evaluate('window.scrollTo({top: 0, behavior: "instant"})')
        expect(status).not_to_be_in_viewport()
        status.scroll_into_view_if_needed()
        expect(status).to_have_text('¡Gracias! Te contactaremos pronto.')
        self.assertEqual(page.evaluate('window.dataLayer'), [QUOTE_SUCCESS_EVENT])

        button.click()
        expect(form.locator('#name-error-2')).to_be_visible()
        expect(page.locator('#closing [role=status]')).to_be_empty()
        self.assertEqual(page.evaluate('window.dataLayer'), [QUOTE_SUCCESS_EVENT])
        self.assertEqual(len(requests), 1)

    def test_all_campaign_forms_share_the_original_template(self):
        page = self.page(width=1440)
        deliveries = []

        def email(route):
            deliveries.append(route.request.post_data_json)
            route.fulfill(status=200, body='OK', headers={'Access-Control-Allow-Origin': '*'})

        page.route(CAMPAIGN_MAIL_URL, email)
        for name in CAMPAIGNS:
            page.goto(f'{self.base_url}/landing/{name}/')
            for section in ('#inicio', '#closing'):
                with self.subTest(campaign=name, section=section):
                    form = page.locator(f'{section} form')
                    form.locator('[name=name]').fill('Cliente de prueba')
                    form.locator('[name=email]').fill('prueba@example.com')
                    form.locator('[name=phone]').fill('+56912345678')
                    form.locator('[type=submit]').click()
                    expect(page.locator(f'{section} [role=status]')).to_have_text(
                        '¡Gracias! Te contactaremos pronto.'
                    )
            self.assertEqual(page.evaluate('window.dataLayer'), [QUOTE_SUCCESS_EVENT] * 2)
        self.assertEqual(len(deliveries), 8)
        for delivery in deliveries:
            self.assertEqual(delivery['template_id'], CONTACT_TEMPLATE)
            self.assertEqual(delivery['template_params']['to_email'], 'prueba@example.com')
            self.assertEqual(delivery['template_params']['reply_to'], 'prueba@example.com')

    def test_campaign_email_error_preserves_form_and_offers_contact_link(self):
        page = self.page(width=1440)
        page.route(CAMPAIGN_MAIL_URL, lambda route: route.fulfill(
            status=503, body='Prueba de error', headers={'Access-Control-Allow-Origin': '*'}
        ))
        page.goto(f'{self.base_url}/landing/remodelaciones/')
        form = page.locator('#inicio form')
        form.locator('[name=name]').fill('Cliente de prueba')
        form.locator('[name=email]').fill('prueba@example.com')
        form.locator('[name=phone]').fill('+56912345678')
        form.get_by_role('button', name='Quiero mi cotización gratis').click()
        expect(page.locator('#inicio [role=status]')).to_have_text(
            'Ocurrió un error al enviar el formulario. Intenta nuevamente.'
        )
        expect(form.locator('[name=name]')).to_have_value('Cliente de prueba')
        fallback = page.locator('#inicio [data-quote-fallback]')
        expect(fallback).to_be_visible()
        expect(fallback).to_have_attribute('href', f'mailto:{CONTACT_RECIPIENT}')
        self.assertIsNone(page.evaluate('window.dataLayer'))

    def test_campaign_email_timeout_restores_fields_and_both_submission_buttons(self):
        page = self.page(width=1440)
        page.clock.install()
        page.route(CAMPAIGN_MAIL_URL, lambda route: self.addCleanup(route.abort))
        page.goto(f'{self.base_url}/landing/remodelaciones/')
        form = page.locator('#inicio form')
        name = form.locator('[name=name]')
        name.fill('Cliente de prueba')
        form.locator('[name=email]').fill('prueba@example.com')
        form.locator('[name=phone]').fill('+56912345678')
        top_button = form.locator('[type=submit]')
        closing_button = page.locator('#closing [type=submit]')

        with page.expect_request(CAMPAIGN_MAIL_URL):
            top_button.click()
        expect(name).not_to_be_editable()
        expect(top_button).to_be_disabled()
        expect(closing_button).to_be_disabled()

        page.clock.run_for(15000)
        expect(page.locator('#inicio [role=status]')).to_have_text(
            'No pudimos confirmar el envío. Puedes escribirnos por correo.'
        )
        expect(page.locator('#inicio [data-quote-fallback]')).to_be_visible()
        self.assertIsNone(page.evaluate('window.dataLayer'))
        expect(name).to_have_value('Cliente de prueba')
        expect(name).to_be_editable()
        expect(top_button).to_be_enabled()
        expect(closing_button).to_be_enabled()

    def test_contact_link_works_if_script_fails_to_load(self):
        page = self.page(width=1440)
        page.route('**/assets/contact.js', lambda route: route.abort())
        for path in ('/cotiza/', *(f'/landing/{name}/' for name in CAMPAIGNS)):
            with self.subTest(path=path):
                page.goto(self.base_url + path)
                for form in page.locator('form').all():
                    expect(form).to_be_hidden()
                    fallback = form.locator('xpath=following-sibling::*[1]')
                    expect(fallback).to_be_visible()
                    expect(fallback).to_have_attribute('href', f'mailto:{CONTACT_RECIPIENT}')

    def test_gallery_uses_reference_framing_and_controls_change_the_photo(self):
        for width in (320, 390, 1440):
            with self.subTest(width=width):
                page = self.page(width)
                page.goto(f'{self.base_url}/landing/construcciones/')
                photo = page.locator('[data-gallery-image]').first
                height, frame_height, fit = photo.evaluate(
                    '(img) => [img.clientHeight, img.parentElement.clientHeight, getComputedStyle(img).objectFit]'
                )
                self.assertEqual((height, fit), (max(frame_height, 500), 'contain'))
                first_photo = photo.get_attribute('src')
                page.get_by_role('button', name='Foto siguiente').first.click()
                expect(photo).not_to_have_attribute('src', first_photo)
                self.assertGreater(photo.evaluate('(img) => img.decode().then(() => img.naturalWidth)'), 0)
                page.get_by_role('button', name='Foto anterior').first.click()
                expect(photo).to_have_attribute('src', first_photo)

    def test_gallery_preserves_visible_photo_if_the_next_image_fails(self):
        page = self.page(width=1440)
        broken_photo = 'vivienda-solida-02.webp'
        page.route(f'**/{broken_photo}', lambda route: route.abort())
        page.goto(f'{self.base_url}/landing/construcciones/')
        photo = page.locator('[data-gallery-image]').first
        photo.scroll_into_view_if_needed()
        first_photo = photo.get_attribute('src')
        next_button = page.get_by_role('button', name='Foto siguiente').first
        with page.expect_event('requestfailed', predicate=lambda request: request.url.endswith(broken_photo)):
            next_button.click()
        expect(photo).to_have_attribute('src', first_photo)
        self.assertGreater(photo.evaluate('(img) => img.decode().then(() => img.naturalWidth)'), 0)

        next_button.click()
        expect(photo).to_have_attribute('aria-label', 'Vivienda Solida, foto 3 de 8')

    def test_gallery_uses_the_latest_choice_while_an_image_is_still_loading(self):
        page = self.page(width=1440)
        page.route('**/vivienda-solida-02.webp', lambda route: self.addCleanup(route.abort))
        page.goto(f'{self.base_url}/landing/construcciones/')
        photo = page.locator('[data-gallery-image]').first
        first_photo = photo.get_attribute('src')
        next_button = page.get_by_role('button', name='Foto siguiente').first
        with page.expect_request('**/vivienda-solida-02.webp'):
            next_button.click()
        expect(photo).to_have_attribute('src', first_photo)

        next_button.click()
        expect(photo).to_have_attribute('aria-label', 'Vivienda Solida, foto 3 de 8')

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

    def test_campaign_hero_cta_moves_keyboard_focus_to_the_form_section(self):
        page = self.page()
        page.goto(f'{self.base_url}/landing/ampliaciones/')
        page.locator('[data-hero-quote]').press('Enter')
        expect(page.locator('#closing')).to_be_focused()
        page.keyboard.press('Tab')
        expect(page.locator('#closing [name=name]')).to_be_focused()

    def test_campaign_accordion_keeps_only_one_question_open(self):
        page = self.page()
        page.goto(f'{self.base_url}/landing/terrazas/#faq')
        questions = page.locator('#faq details')
        questions.nth(0).locator('summary').click()
        expect(questions.nth(0).locator('.faq-answer')).to_be_visible()
        questions.nth(1).locator('summary').click()
        expect(questions.nth(0).locator('.faq-answer')).to_be_hidden()
        expect(questions.nth(1).locator('.faq-answer')).to_be_visible()

    def test_campaign_carousels_play_automatically(self):
        page = self.page(reduced_motion='no-preference')
        page.goto(f'{self.base_url}/landing/construcciones/#proyectos')
        photo = page.locator('[data-gallery-image]').first
        photo.scroll_into_view_if_needed()
        expect(photo).to_have_attribute('aria-label', 'Vivienda Solida, foto 2 de 8', timeout=6000)
        expect(page.get_by_role('button', name='Ir a la reseña 2')).to_have_attribute('aria-current', 'true', timeout=6000)

    def test_campaign_reviews_respond_to_a_horizontal_touch_gesture(self):
        page = self.page(is_mobile=True, has_touch=True)
        page.goto(f'{self.base_url}/landing/ampliaciones/#reviews')
        list_box = page.locator('#reviews .slick-list').bounding_box()
        y = round(list_box['y'] + list_box['height'] / 2)
        x = round(list_box['x'] + list_box['width']) - 25
        swipe(page, x, y, -220, 0)
        expect(page.get_by_role('button', name='Ir a la reseña 2')).to_have_attribute('aria-current', 'true')

    def test_mobile_comparison_ignores_vertical_scroll_and_keeps_touch_controls(self):
        page = self.page(is_mobile=True, has_touch=True)
        page.goto(f'{self.base_url}/landing/ampliaciones/#proyectos')
        comparison = page.locator('[data-comparison]').first
        slider = comparison.get_by_role('slider')
        comparison.scroll_into_view_if_needed()
        box = comparison.bounding_box()
        x = round(box['x'] + box['width'] * .78)
        y = round(box['y'] + box['height'] * .70)
        initial_scroll = page.evaluate('window.scrollY')
        swipe(page, x, y, 0, -120)
        page.wait_for_function('start => window.scrollY > start', arg=initial_scroll)
        expect(slider).to_have_attribute('aria-valuenow', '50')

        comparison.scroll_into_view_if_needed()
        box = comparison.bounding_box()
        y = round(box['y'] + box['height'] / 2)
        swipe(page, round(box['x'] + box['width'] * .25), y, round(box['width'] * .45), 0)
        self.assertAlmostEqual(int(slider.get_attribute('aria-valuenow')), 70, delta=2)
        page.touchscreen.tap(round(box['x'] + box['width'] * .40), y)
        self.assertAlmostEqual(int(slider.get_attribute('aria-valuenow')), 40, delta=2)

    def test_visible_review_copy_can_open_its_link_without_adding_a_tab_stop(self):
        page = self.page(width=1440)
        page.context.route('https://share.google/**', lambda route: route.fulfill(body='Reseña simulada'))
        page.goto(f'{self.base_url}/landing/ampliaciones/#reviews')
        review = page.locator('#reviews .slick-slide[aria-hidden=true]').nth(1).locator('.reviews-link')
        expect(review).to_have_attribute('tabindex', '-1')
        url = review.get_attribute('href')
        with page.expect_popup() as popup:
            review.click()
        popup.value.wait_for_url(url)


if __name__ == '__main__':
    main()
