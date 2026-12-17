import {stripTypeScriptTypes} from 'node:module';
import {readFileSync, writeFileSync} from 'node:fs';
const js=stripTypeScriptTypes(readFileSync('metric.ts','utf8')).split('\n').map(s=>s.trimEnd()).join('\n').trimStart();
writeFileSync('metric.js',js);
