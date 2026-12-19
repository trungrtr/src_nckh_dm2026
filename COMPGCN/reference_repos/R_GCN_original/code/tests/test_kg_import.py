import csv
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.kg_import import NODE_KEYS, entity_key, prepare_dataset, split_triples
from common import io


class ImportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.source = self.root / 'csv'
        self.source.mkdir()
        for kind, key in NODE_KEYS.items():
            ids = ['shared'] if kind in ('Bai', 'CLO', 'MucTieuHocPhan') else [kind + str(i) for i in range(8)]
            rows = [{key: name, 'description': 'Tiếng Việt, nội dung\nhai dòng'} for name in ids]
            if kind == 'CLO':
                rows.append(dict(rows[0], description='Another record for the same CLO'))
            self.write(kind + '.csv', [key, 'description'], rows)
        for rel, target in [('HAS_LESSON', 'shared'), ('HAS_CLO', 'shared'), ('HAS_OBJECTIVE', 'shared')]:
            self.write_edges(rel, [('HocPhan0', target)])
        pairs = [('HocPhan' + str(i), 'KyNangESCO' + str(j)) for i in range(8) for j in range(8)]
        self.write_edges('TEACHES_SKILL', pairs + [pairs[0]])
        self.write_edges('SUPPORTS_SKILL', pairs)
        self.write_edges('HAS_CONCEPT', [('HocPhan' + str(i), 'ConceptTag' + str(j)) for i in range(8) for j in range(8)])

    def tearDown(self):
        self.temp.cleanup()

    def write(self, name, fields, rows):
        with (self.source / name).open('w', encoding='utf-8-sig', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)

    def write_edges(self, relation, pairs):
        self.write('rel_' + relation + '.csv', ['source_id', 'target_id', 'type'],
                   [{'source_id': h, 'target_id': t, 'type': relation} for h, t in pairs])

    def test_namespaces_metadata_and_splits(self):
        output = self.root / 'output'
        report = prepare_dataset(self.source, output)
        self.assertEqual(report['duplicate_relation_rows'], 1)
        self.assertEqual(report['ambiguous_raw_ids_namespaced'], 1)
        metadata = json.loads((output / 'entities.json').read_text(encoding='utf-8'))
        self.assertNotEqual(entity_key('Bai', 'shared'), entity_key('CLO', 'shared'))
        self.assertEqual(len(metadata['CLO:shared']['records']), 2)
        self.assertIn('Tiếng Việt', metadata['Bai:shared']['records'][0]['description'])
        splits = {s: set(tuple(line.split('\t')) for line in (output / (s + '.txt')).read_text(encoding='utf-8').splitlines())
                  for s in ('train', 'valid', 'test')}
        pairs = {s: {tuple(sorted((h, t))) for h, r, t in values} for s, values in splits.items()}
        for a, b in [('train', 'valid'), ('train', 'test'), ('valid', 'test')]:
            self.assertFalse(pairs[a] & pairs[b])
        train_nodes = {e for h, r, t in splits['train'] for e in (h, t)}
        train_rels = {r for h, r, t in splits['train']}
        for split in ('valid', 'test'):
            self.assertTrue(splits[split])
            self.assertTrue({e for h, r, t in splits[split] for e in (h, t)} <= train_nodes)
            self.assertTrue({r for h, r, t in splits[split]} <= train_rels)
        loaded = io.read_triplets_as_list(str(output / 'train.txt'), str(output / 'entities.dict'), str(output / 'relations.dict'))
        self.assertEqual(len(loaded), len(splits['train']))

    def test_zip_directory_parity_and_reproducibility(self):
        archive = self.root / 'input.zip'
        with zipfile.ZipFile(str(archive), 'w') as z:
            for path in sorted(self.source.iterdir()):
                z.write(str(path), 'nested/export/' + path.name)
        a = prepare_dataset(self.source, self.root / 'a')
        b = prepare_dataset(archive, self.root / 'b')
        self.assertEqual(a['sha256'], b['sha256'])
        self.assertEqual(a['sha256'], prepare_dataset(archive, self.root / 'a')['sha256'])

    def test_unknown_and_ambiguous_endpoints_rejected(self):
        self.write_edges('EVIDENCE_FOR', [('missing', 'KyNangESCO0')])
        with self.assertRaisesRegex(ValueError, 'unknown or ambiguous'):
            prepare_dataset(self.source, self.root / 'bad')
        self.write_edges('EVIDENCE_FOR', [('shared', 'KyNangESCO0')])
        with self.assertRaisesRegex(ValueError, 'unknown or ambiguous'):
            prepare_dataset(self.source, self.root / 'bad')
        self.assertFalse((self.root / 'bad').exists())

    def test_existing_non_generated_data_is_preserved(self):
        output = self.root / 'existing'
        output.mkdir()
        (output / 'train.txt').write_text('original', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'Refusing to overwrite'):
            prepare_dataset(self.source, output)
        self.assertEqual((output / 'train.txt').read_text(encoding='utf-8'), 'original')

    def test_invalid_ratios_and_unsplittable_graph(self):
        with self.assertRaises(ValueError):
            split_triples([('a', 'r', 'b')], valid_ratio=0.8, test_ratio=0.8)
        with self.assertRaisesRegex(ValueError, 'Not enough connected data'):
            split_triples([('a', 'r', 'b')])


if __name__ == '__main__':
    unittest.main()
