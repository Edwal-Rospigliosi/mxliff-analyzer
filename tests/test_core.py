from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from mxliff_toolkit.parser import count_words, match_bucket, confirmation
from mxliff_toolkit.statistics import analyze_file, combine


def test_helpers():
    assert count_words('one two  three') == 3
    assert match_bucket({'score': '1.01'}) == 'Context match'
    assert match_bucket({'score': '1.0'}) == '100%'
    assert confirmation({'confirmed': '2'}) == 'Confirmed'
    assert confirmation({'confirmed': '1'}) == 'Partial'


def test_statistics(tmp_path):
    sample = tmp_path / 'sample.mxliff'
    sample.write_text('''<?xml version="1.0" encoding="UTF-8"?>
<xliff version="1.2">
  <file><body>
    <trans-unit id="1" confirmed="0" score="0"><source>Hello world</source><target>Hola mundo</target></trans-unit>
    <trans-unit id="2" locked="true" confirmed="0"><source>Locked text here</source><target/></trans-unit>
    <trans-unit id="3" confirmed="2" score="1.0"><source>Confirmed item</source><target>Elemento</target></trans-unit>
  </body></file>
</xliff>''', encoding='utf-8')
    s = analyze_file(sample)
    assert s.total_segments == 3
    assert s.locked_segments == 1
    assert s.unlocked_segments == 2
    assert s.confirmed_segments == 1
    assert s.remaining_segments == 1
    assert s.unlocked_words == 4
    total = combine([s], 'TOTAL')
    assert total.total_segments == 3
    assert total.unlocked_words == 4

from mxliff_toolkit.repetitions import RepetitionOptions, analyze_repetitions


def test_repetition_analysis(tmp_path):
    sample = tmp_path / 'reps.mxliff'
    sample.write_text('''<?xml version="1.0" encoding="UTF-8"?>
<xliff version="1.2"><file><body>
  <trans-unit id="1"><source>Click Next.</source><target>Haga clic en Siguiente.</target></trans-unit>
  <trans-unit id="2"><source>Click Next.</source><target>Seleccione Siguiente.</target></trans-unit>
  <trans-unit id="3"><source>Save</source><target>Guardar</target></trans-unit>
  <trans-unit id="4"><source>Save</source><target>Guardar</target></trans-unit>
  <trans-unit id="5" locked="true"><source>Save</source><target>Guardar</target></trans-unit>
</body></file></xliff>''', encoding='utf-8')

    groups = analyze_repetitions([sample])
    assert len(groups) == 2
    click = next(g for g in groups if g.source == 'Click Next.')
    save = next(g for g in groups if g.source == 'Save')
    assert click.count == 2
    assert click.inconsistent is True
    assert save.count == 2
    assert save.inconsistent is False

    inconsistent = analyze_repetitions(
        [sample],
        RepetitionOptions(only_inconsistent=True),
    )
    assert [g.source for g in inconsistent] == ['Click Next.']

    including_locked = analyze_repetitions(
        [sample],
        RepetitionOptions(ignore_locked=False),
    )
    save_all = next(g for g in including_locked if g.source == 'Save')
    assert save_all.count == 3
