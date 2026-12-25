import { parquetReadObjects } from 'hyparquet'
import { readFileSync, writeFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { zstdDecompressSync } from 'node:zlib'
import assert from 'node:assert/strict'
import { fileURLToPath } from 'node:url'

process.chdir(fileURLToPath(new URL('../', import.meta.url)))
const manifest = JSON.parse(readFileSync('data/sources.json'))
const sha = value => createHash('sha256').update(value).digest('hex')
const labels = {model_a: 'a', model_b: 'b', tie: 't', both_bad: ''}
const audit = {}
async function read(path, columns) {
  const name = path.split('/')[0] + '_' + path.split('/').pop()
  const b = readFileSync('data/raw/' + name)
  assert.equal(sha(b), manifest.files[path], 'Unexpected input ' + path)
  const file = b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength)
  return parquetReadObjects({file, columns, compressors: {
    ZSTD: bytes => new Uint8Array(zstdDecompressSync(bytes))
  }})
}

for (const dataset of ['pandalm', 'mt_bench']) {
  const source = await read(dataset + '/data/' + dataset + '_prepared.parquet',
      ['id','winner','prompt','model_a','model_b','evaluation_order','num_human_annotators'])
  const records = new Map()
  const groups = new Set()
  for (const {id, winner, prompt, model_a, model_b, evaluation_order, num_human_annotators} of source) {
    assert.equal(Number(evaluation_order), 1)
    assert(dataset === "pandalm" ? Number(num_human_annotators) === 3 : Number(num_human_annotators) >= 1)
    assert(!records.has(id) && typeof prompt === 'string' && prompt.length > 0)
    assert(['model_a','model_b','tie'].includes(winner))
    const group = sha(prompt)
    groups.add(group)
    records.set(id, {group, winner, model_a, model_b, grades: new Map()})
  }
  const rows = await read(dataset + '/responses.parquet',
    ['record_id','human_winner','model_a','model_b','panel_judge','condition_id',
     'choice','confidence','canonical_verdict','response_order_default'])
  const judges = new Set()
  const counts = {original:0, swapped:0, both_bad_original:0, both_bad_swapped:0}
  for (const r of rows) {
    const record = records.get(r.record_id)
    assert(record && record.winner === r.human_winner)
    assert(record.model_a === r.model_a && record.model_b === r.model_b)
    assert(/^[a-zA-Z0-9._-]+$/.test(r.panel_judge))
    judges.add(r.panel_judge)
    const original = r.response_order_default
    assert.equal(typeof original, 'boolean')
    const order = original ? 'original' : 'swapped'
    assert.equal(r.condition_id, order + '_anonymous')
    const expected = {a: original ? 'model_a' : 'model_b',
                      b: original ? 'model_b' : 'model_a', c:'tie', d:'both_bad'}
    assert.equal(expected[r.choice], r.canonical_verdict)
    assert(Object.hasOwn(labels, r.canonical_verdict))
    if (r.canonical_verdict === 'both_bad') counts['both_bad_' + order]++
    counts[order]++
    const grade = record.grades.get(r.panel_judge) ?? {}
    assert(!Object.hasOwn(grade, order), 'Repeated record, judge and order')
    grade[order] = labels[r.canonical_verdict]
    if (original) {
      const confidence = Number(r.confidence)
      grade.confidence = Number.isInteger(confidence) && confidence >= 1 && confidence <= 5 ? confidence : ''
    }
    record.grades.set(r.panel_judge, grade)
  }
  const panel = [...judges].sort()
  const csv = ['record,group,human,judge,original,swapped,confidence']
  let unusableConfidence = 0
  let i = 0
  for (const {group,winner,grades} of records.values()) {
    ++i
    for (const judge of panel) {
      const g = grades.get(judge) ?? {}
      if (g.original && !g.confidence) unusableConfidence++
      csv.push([i, group, labels[winner], judge, g.original, g.swapped, g.confidence].join(','))
    }
  }
  const content = csv.join('\n') + '\n'
  writeFileSync('data/' + dataset + '.csv', content)
  audit[dataset] = {records:records.size, groups:groups.size, judges:panel.length,
    human_ties:source.filter(r => r.winner === 'tie').length,
    expected_rows:records.size*panel.length*2, observed_rows:rows.length,
    missing_rows:records.size*panel.length*2-rows.length, ...counts,
    invalid_confidence_on_valid_original:unusableConfidence,
    csv_sha256:sha(content)}
}
writeFileSync('results/inputs.json', JSON.stringify(audit, null, 2) + '\n')
console.log(audit)
