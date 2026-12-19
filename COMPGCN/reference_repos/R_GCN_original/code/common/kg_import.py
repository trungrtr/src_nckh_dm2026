"""Convert syllabus/ESCO CSV exports to the R-GCN triple format (UTF-8)."""
import csv
import hashlib
import io
import json
import random
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import quote


NODE_KEYS = {
    'HocPhan': 'ma_hoc_phan', 'Bai': 'lesson_id', 'CLO': 'clo_id',
    'MucTieuHocPhan': 'mucTieu_id', 'ConceptTag': 'normalized',
    'KyNangESCO': 'skill_uri',
}
RELATION_TYPES = {
    'HAS_CLO': ('HocPhan', 'CLO'),
    'HAS_LESSON': ('HocPhan', 'Bai'),
    'HAS_OBJECTIVE': ('HocPhan', 'MucTieuHocPhan'),
    'HAS_CONCEPT': (None, 'ConceptTag'),
    'EVIDENCE_FOR': (None, None),
    'TEACHES_SKILL': ('HocPhan', 'KyNangESCO'),
    'TEACHES_KNOWLEDGE': ('HocPhan', 'KyNangESCO'),
    'SUPPORTS_SKILL': ('HocPhan', 'KyNangESCO'),
    'SUPPORTS_KNOWLEDGE': ('HocPhan', 'KyNangESCO'),
}


def entity_key(node_type, raw_id):
    # Namespace IDs: a lesson and a CLO can have exactly the same source ID.
    return node_type + ':' + quote(raw_id, safe='')


def read_tables(source):
    source = Path(source)
    tables = {}

    def add(name, data):
        name = Path(name).name
        if name in tables:
            raise ValueError('Multiple CSV files with the same name: ' + name)
        reader = csv.DictReader(io.StringIO(data.decode('utf-8-sig')))
        rows = list(reader)
        if not reader.fieldnames or any(None in row or None in row.values() for row in rows):
            raise ValueError('Malformed CSV: ' + name)
        tables[name] = (reader.fieldnames, rows)

    if source.is_file() and zipfile.is_zipfile(str(source)):
        # Read members directly, never extract untrusted ZIP paths.
        with zipfile.ZipFile(str(source)) as archive:
            for member in archive.infolist():
                if not member.is_dir() and member.filename.lower().endswith('.csv'):
                    add(member.filename, archive.read(member))
    elif source.is_dir():
        for filename in sorted(source.rglob('*.csv')):
            add(filename.name, filename.read_bytes())
    else:
        raise ValueError('Expected a ZIP file or a directory containing CSV files: ' + str(source))
    if not tables:
        raise ValueError('No CSV files found in ' + str(source))
    return tables


def split_triples(triples, seed=42, valid_ratio=0.1, test_ratio=0.1):
    """Hold out entire entity pairs; retain training coverage of nodes/relations."""
    if not (0 < valid_ratio < 1 and 0 < test_ratio < 1 and valid_ratio + test_ratio < 1):
        raise ValueError('Validation/test ratios must be positive and sum to less than 1.')
    triples = sorted(set(triples))
    groups = defaultdict(list)
    for triple in triples:
        groups[tuple(sorted((triple[0], triple[2])))].append(triple)
    keys = sorted(groups)
    rng = random.Random(seed)
    rng.shuffle(keys)
    entities = Counter(e for t in triples for e in (t[0], t[2]))
    relations = Counter(t[1] for t in triples)
    held_out = set()
    result = {'valid': [], 'test': []}
    for split, ratio in [('valid', valid_ratio), ('test', test_ratio)]:
        target = max(1, int(len(triples) * ratio))
        for key in keys:
            if len(result[split]) >= target:
                break
            if key in held_out:
                continue
            group = groups[key]
            ec = Counter(e for t in group for e in (t[0], t[2]))
            rc = Counter(t[1] for t in group)
            if any(entities[e] <= count for e, count in ec.items()):
                continue
            if any(relations[r] <= count for r, count in rc.items()):
                continue
            entities.subtract(ec)
            relations.subtract(rc)
            result[split].extend(group)
            held_out.add(key)
    result['train'] = [t for key in keys if key not in held_out for t in groups[key]]
    if any(not result[s] for s in ('train', 'valid', 'test')):
        raise ValueError('Not enough connected data for non-empty train/valid/test splits.')
    for values in result.values():
        values.sort()
        rng.shuffle(values)
    return result


def prepare_dataset(source, output, seed=42, valid_ratio=0.1, test_ratio=0.1):
    tables = read_tables(source)
    nodes = {}
    raw_lookup = defaultdict(set)
    counts = {}
    for node_type, id_column in NODE_KEYS.items():
        filename = node_type + '.csv'
        if filename not in tables:
            raise ValueError('Missing node table: ' + filename)
        fields, rows = tables[filename]
        if id_column not in fields:
            raise ValueError(filename + ': missing ID column ' + id_column)
        counts[node_type] = {'rows': len(rows), 'unique_nodes': 0}
        for line, row in enumerate(rows, 2):
            raw_id = row[id_column].strip()
            if not raw_id:
                raise ValueError('{}:{}: empty ID'.format(filename, line))
            key = entity_key(node_type, raw_id)
            if key not in nodes:
                nodes[key] = {'type': node_type, 'source_id': raw_id, 'records': []}
                counts[node_type]['unique_nodes'] += 1
            # Preserve all metadata rows, even when their source IDs repeat.
            nodes[key]['records'].append(row)
            raw_lookup[raw_id].add(node_type)

    def resolve(raw_id, required_type, context):
        raw_id = raw_id.strip()
        candidates = raw_lookup.get(raw_id, set())
        if required_type:
            candidates = candidates.intersection({required_type})
        if len(candidates) != 1:
            raise ValueError('{}: unknown or ambiguous endpoint {!r}, types={}'.format(
                context, raw_id, sorted(candidates)))
        return entity_key(next(iter(candidates)), raw_id)

    edges = defaultdict(list)
    relation_rows = Counter()
    for filename, (fields, rows) in sorted(tables.items()):
        if not filename.startswith('rel_'):
            if filename[:-4] not in NODE_KEYS:
                raise ValueError('Unsupported node table: ' + filename)
            continue
        relation = filename[4:-4]
        if relation not in RELATION_TYPES:
            raise ValueError('Unsupported relation table: ' + filename)
        if not {'source_id', 'target_id', 'type'}.issubset(fields):
            raise ValueError('Missing relationship columns in ' + filename)
        head_type, tail_type = RELATION_TYPES[relation]
        for line, row in enumerate(rows, 2):
            context = '{}:{}'.format(filename, line)
            if row['type'].strip() != relation:
                raise ValueError(context + ': relationship type does not match filename')
            head = resolve(row['source_id'], head_type, context)
            tail = resolve(row['target_id'], tail_type, context)
            edges[(head, relation, tail)].append(row)
            relation_rows[relation] += 1
    if not edges:
        raise ValueError('No relationship rows found.')

    triples = sorted(edges)
    splits = split_triples(triples, seed, valid_ratio, test_ratio)
    entity_names = sorted(nodes)
    relation_names = sorted(relation_rows)
    connected = {e for t in triples for e in (t[0], t[2])}
    report = {
        'format': 'syllabus-esco-rgcn-v1', 'source': str(Path(source).resolve()),
        'seed': seed, 'requested_ratios': {'valid': valid_ratio, 'test': test_ratio},
        'split_policy': 'unordered entity pairs kept together; train covers all connected entities and relations',
        'entities': len(nodes), 'connected_entities': len(connected),
        'isolated_entities': len(nodes) - len(connected), 'relations': len(relation_names),
        'input_relation_rows': sum(relation_rows.values()), 'unique_triples': len(triples),
        'duplicate_relation_rows': sum(relation_rows.values()) - len(triples),
        'ambiguous_raw_ids_namespaced': sum(len(v) > 1 for v in raw_lookup.values()),
        'node_tables': counts,
        'splits': {s: {'triples': len(ts), 'relations': dict(Counter(t[1] for t in ts))}
                   for s, ts in splits.items()},
        'features': 'Topology only. Text and edge attributes retained as metadata, not model features.',
    }
    output = Path(output)
    if output.exists() and any(output.iterdir()):
        manifest = output / 'import_report.json'
        if not manifest.is_file() or json.loads(manifest.read_text(encoding='utf-8')).get('format') != report['format']:
            raise ValueError('Refusing to overwrite a non-generated dataset: ' + str(output))
    output.mkdir(parents=True, exist_ok=True)
    for filename, names in [('entities.dict', entity_names), ('relations.dict', relation_names)]:
        with (output / filename).open('w', encoding='utf-8', newline='') as stream:
            for index, name in enumerate(names):
                stream.write('{}\t{}\n'.format(index, name))
    for split, values in splits.items():
        with (output / (split + '.txt')).open('w', encoding='utf-8', newline='') as stream:
            for triple in values:
                stream.write('\t'.join(triple) + '\n')
    with (output / 'entities.json').open('w', encoding='utf-8') as stream:
        json.dump(nodes, stream, ensure_ascii=False, indent=2)
    with (output / 'relations_metadata.jsonl').open('w', encoding='utf-8') as stream:
        for triple in triples:
            stream.write(json.dumps({'triple': triple, 'records': edges[triple]}, ensure_ascii=False) + '\n')
    report['sha256'] = {name: hashlib.sha256((output / name).read_bytes()).hexdigest()
                        for name in ['entities.dict', 'relations.dict', 'train.txt', 'valid.txt', 'test.txt']}
    (output / 'import_report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    return report
