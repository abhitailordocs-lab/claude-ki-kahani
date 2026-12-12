// Writes src/icon-names.json: every icon name lucide-react exports, so scripts can be checked.
import { writeFileSync } from "node:fs";
import * as lucide from "lucide-react";
const names = Object.keys(lucide.icons ?? {}).sort();
writeFileSync(new URL("../src/icon-names.json", import.meta.url), JSON.stringify(names));
console.log(`icon-names.json: ${names.length} icons`);
