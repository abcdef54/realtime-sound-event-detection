import { searchText } from "./library";

// Search over whole tokens, not substrings: "3.2" does not match "63.2", and "fire" does not match "fireworks".
// A token is a run of letters and digits; a decimal number such as 3.5 or 44,7 stays one token.
const tokenPattern = /[\p{L}\p{N}]+(?:[.,]\p{N}+)*/gu;
const weights = { title: 10, tags: 8, id: 5, headings: 4, body: 1 };
const inflections = /^(?:s|es|ed|ing|er|ers)$/;

export function tokens(text) {
  return searchText(text).match(tokenPattern) ?? [];
}

function field(list) {
  const counts = new Map();
  for (const token of list) counts.set(token, (counts.get(token) ?? 0) + 1);
  return { list, unique: [...counts.keys()], counts };
}

const indexes = new Map();

// The searchable fields of a report, built once. Link targets are dropped: a report that only links to
// ../tyto_3.6/README.md is not about Tyto 3.6.
export function indexReport(report) {
  if (!indexes.has(report.id)) indexes.set(report.id, buildIndex(report));
  return indexes.get(report.id);
}

function buildIndex(report) {
  const body = report.body.replace(/\]\([^)]*\)/g, "]");
  const headings = body.split("\n").filter(line => /^#{1,6}\s/.test(line)).join("\n");
  return {
    title: field(tokens(report.title)),
    id: field(tokens(report.id.replace(/(?:^|\/)(?:README|report)\.md$|\.md$/, ""))),
    headings: field(tokens(headings)),
    body: field(tokens(body)),
  };
}

// Quoted text must appear as a phrase; every other word must appear somewhere. Only the last word, while it is
// still being typed, may match the start of a longer word.
export function parseQuery(query) {
  const phrases = [...query.matchAll(/"([^"]*)"/g)].map(match => tokens(match[1])).filter(list => list.length);
  const words = tokens(query.replace(/"[^"]*"?/g, " "));
  const typing = words.length > 0 && /[\p{L}\p{N}]$/u.test(query);
  return { phrases, words, typing };
}

const isNumber = word => /^\p{N}+(?:[.,]\p{N}+)*$/u.test(word);

// 1 for the same word, 0.8 for an English inflection of it (cry / crying, alarm / alarms), 0.5 for a prefix of the
// word being typed, 0 otherwise. Numbers match only exactly.
function wordMatch(word, token, typing) {
  if (token === word) return 1;
  if (isNumber(word) || !token.startsWith(word)) return 0;
  if (inflections.test(token.slice(word.length))) return 0.8;
  return typing ? 0.5 : 0;
}

function bestIn(word, unique, typing) {
  let best = 0;
  for (const token of unique) {
    best = Math.max(best, wordMatch(word, token, typing));
    if (best === 1) break;
  }
  return best;
}

function countPhrase(list, phrase) {
  let count = 0;
  for (let i = 0; i + phrase.length <= list.length; i += 1) {
    if (phrase.every((word, j) => list[i + j] === word)) count += 1;
  }
  return count;
}

// Score of one report, or 0 when it does not match. Higher for matches in the title, the tags, the file path and
// the headings than in the body, and for the query words appearing together as a phrase.
export function scoreReport(index, tagNames, query) {
  const fields = { ...index, tags: field(tokens(tagNames.join(" "))) };
  let score = 0;
  for (const [i, word] of query.words.entries()) {
    const typing = query.typing && i === query.words.length - 1;
    let best = 0;
    for (const [name, weight] of Object.entries(weights)) {
      best = Math.max(best, weight * bestIn(word, fields[name].unique, typing));
    }
    if (!best) return 0;
    score += best + Math.min(10, fields.body.counts.get(word) ?? 0) * 0.1;
  }
  for (const phrase of query.phrases) {
    const found = Object.keys(weights).some(name => countPhrase(fields[name].list, phrase));
    if (!found) return 0;
    score += 10;
  }
  if (query.words.length > 1) {
    score += 15 * Math.min(1, countPhrase(fields.title.list, query.words))
      + 10 * Math.min(1, countPhrase(fields.tags.list, query.words))
      + 6 * Math.min(1, countPhrase(fields.headings.list, query.words))
      + Math.min(3, countPhrase(fields.body.list, query.words));
  }
  return score;
}
