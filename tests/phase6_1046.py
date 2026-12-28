"""v10.46 Phase 6 slice 2: qualification snapshot authority.

Engine GCC8.read.finalsQualification() is the single authority:
recorded decision counts only as a real boolean; crafted truthy
values ("false", 1, {}) fall through to position vs qualifier count.
Unknown position returns null. No page errors.
"""
import os
from playwright.sync_api import sync_playwright

URL = 'file://' + os.path.abspath('releases/playable/GCC-Unified-10.46.html')
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROMIUM'),
                          args=['--no-sandbox'])
    page = b.new_page(viewport={'width': 1280, 'height': 900})
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.goto(URL, wait_until='domcontentloaded')
    page.wait_for_function(
        "window.GCC8 && window.GCC8.read && "
        "typeof window.GCC8.read.finalsQualification === 'function'",
        timeout=15000)
    out = page.evaluate("""() => {
      const q = (st) => window.GCC8.read.finalsQualification(st);
      return {
        count: window.GCC8.read.finalsQualifiers(),
        recordedTrueOut: q({qualifiedTopFour: true, regularSeasonPosition: 6, finals: null}),
        recordedFalseIn: q({qualifiedTopFour: false, regularSeasonPosition: 2, finals: null}),
        craftedStringIn: q({qualifiedTopFour: 'false', regularSeasonPosition: 2, finals: null}),
        craftedStringOut: q({qualifiedTopFour: 'false', regularSeasonPosition: 6, finals: null}),
        craftedOneOut: q({qualifiedTopFour: 1, regularSeasonPosition: 6, finals: null}),
        craftedObjOut: q({qualifiedTopFour: {}, regularSeasonPosition: 6, finals: null}),
        finalsSnapshotFalse: q({qualifiedTopFour: true, regularSeasonPosition: 2,
                                finals: {qualifiedTopFour: false}}),
        finalsCrafted: q({regularSeasonPosition: 6,
                          finals: {qualifiedTopFour: 'false'}}),
        posIn: q({regularSeasonPosition: 2, finals: null}),
        posOut: q({regularSeasonPosition: 6, finals: null}),
        unknown: q({regularSeasonPosition: null, finals: null}),
        unknownCrafted: q({qualifiedTopFour: 'false',
                           regularSeasonPosition: null, finals: null}),
      };
    }""")
    assert out['count'] >= 1, out
    assert out['recordedTrueOut'] is True, out
    assert out['recordedFalseIn'] is False, out
    # Crafted truthy recorded values must not decide qualification.
    assert out['craftedStringIn'] is True, out   # via position 2
    assert out['craftedStringOut'] is False, out  # via position 6
    assert out['craftedOneOut'] is False, out
    assert out['craftedObjOut'] is False, out
    assert out['finalsSnapshotFalse'] is False, out
    assert out['finalsCrafted'] is False, out
    assert out['posIn'] is True and out['posOut'] is False, out
    assert out['unknown'] is None and out['unknownCrafted'] is None, out
    assert not errs, errs
    b.close()
print('phase6_1046 OK', out)
