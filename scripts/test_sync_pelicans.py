import base64
import unittest

import sync_pelicans


SVG_OK = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20"><circle cx="10" cy="10" r="8" fill="red"/></svg>'


class GalleryParserTests(unittest.TestCase):
    def test_parses_model_name_div_and_link_headers(self):
        b64 = base64.b64encode(SVG_OK.encode()).decode()
        html = f'''
        <table>
          <thead><tr><th scope="col">Effort</th>
            <th scope="col"><div class="model-name">gpt-test-a</div><div class="rate">$1</div></th>
            <th scope="col"><a href="https://example.com">gemini-test-b</a></th>
          </tr></thead>
          <tbody><tr><th scope="row">high</th>
            <td><figure><img src="data:image/svg+xml;base64,{b64}" alt="x"><figcaption><span>10 input</span> = 1 cent</figcaption></figure></td>
            <td><figure><img src="data:image/svg+xml;base64,{b64}" alt="y"></figure></td>
          </tr></tbody>
        </table>'''
        cells = sync_pelicans.parse_gallery_cells(html, 'https://static.simonwillison.net/g.html', 'https://simonwillison.net/p/')
        self.assertEqual(len(cells), 2)
        self.assertEqual(cells[0]['model'], 'gpt-test-a')
        self.assertEqual(cells[0]['effort'], 'high')
        self.assertIn('10 input', cells[0]['caption'])
        self.assertEqual(cells[1]['model'], 'gemini-test-b')
        self.assertEqual(cells[1]['gallery_url'], 'https://static.simonwillison.net/g.html')
        self.assertEqual(cells[1]['post_url'], 'https://simonwillison.net/p/')

    def test_non_gallery_html_returns_empty(self):
        self.assertEqual(sync_pelicans.parse_gallery_cells('<html><p>3D demo</p></html>', 'u'), [])


class SanitizeSvgTests(unittest.TestCase):
    def test_strips_scripts_events_foreignobject_and_external_refs(self):
        dirty = '''<svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)" viewBox="0 0 10 10">
          <script>alert(1)</script>
          <foreignObject width="10" height="10"><div>html</div></foreignObject>
          <rect width="5" height="5" onclick="evil()" fill="url(#grad)"/>
          <a href="javascript:alert(1)"><circle r="2"/></a>
          <image href="https://evil.example/x.png" width="2" height="2"/>
          <use href="#ok"/>
          <defs><linearGradient id="grad"><stop offset="0" stop-color="red"/></linearGradient></defs>
        </svg>'''
        clean = sync_pelicans.sanitize_svg(dirty)
        for bad in ('<script', 'onload', 'onclick', 'foreignObject', 'javascript:', 'evil.example'):
            self.assertNotIn(bad, clean)
        self.assertIn('rect', clean)
        self.assertIn('linearGradient', clean)
        self.assertIn('url(#grad)', clean)
        self.assertIn('href="#ok"', clean)

    def test_rejects_doctype_entities_and_non_svg(self):
        with self.assertRaises(ValueError):
            sync_pelicans.sanitize_svg('<!DOCTYPE svg [<!ENTITY xxe SYSTEM "file:///etc/passwd">]><svg/>')
        with self.assertRaises(ValueError):
            sync_pelicans.sanitize_svg('<html><body>nope</body></html>')

    def test_preserves_simple_valid_svg(self):
        out = sync_pelicans.sanitize_svg(SVG_OK)
        self.assertIn('circle', out)
        self.assertIn('viewBox="0 0 20 20"', out)


if __name__ == '__main__':
    unittest.main()
