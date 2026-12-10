import fs from "node:fs/promises";
import path from "node:path";
import { SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const [inputPath, outputDir, previewPath] = process.argv.slice(2);
const source = await Workbook.fromCSV(await fs.readFile(inputPath, "utf8"), { sheetName: "Source" });
const [headers, ...raw] = source.worksheets.getItemAt(0).getUsedRange().values;
const rows = raw.filter((row) => row[0]).map((row) => Object.fromEntries(headers.map((h, i) => [h, row[i]])));
if (rows.length !== 24 || new Set(rows.map((row) => row.case)).size !== 24) {
  throw new Error("Expected all 24 distinct benchmark cases");
}

const number = (value) => value == null || value === "" ? null : Number(value);
const workbook = Workbook.create();
const sheet = workbook.worksheets.add("Comparison");
const first = 8;
const last = first + rows.length - 1;
const notesStart = last + 3;
const ink = "#233B50";
const font = "Helvetica Neue";
sheet.showGridLines = false;
sheet.getRange(`A1:M${notesStart + 6}`).format.font = { name: font, size: 10, color: ink };
sheet.getRange(`A1:M${notesStart + 6}`).format.verticalAlignment = "center";
sheet.getRange("A:A").format.columnWidth = 2.83203125;
const columnWidths = [90, 82, 86, 94, 108, 136, 112, 100, 136, 87, 137, 120];
for (const [i, width] of columnWidths.entries()) {
  const col = String.fromCharCode(66 + i);
  sheet.getRange(`${col}:${col}`).format.columnWidthPx = width;
}

sheet.getRange("B2").values = [["CPLEX and genetic algorithm benchmark"]];
sheet.getRange("B2").format.font = { name: font, bold: true, size: 14, color: ink };
sheet.getRange("B2:M2").format.borders = { bottom: { style: "thin", color: "#BACAD4" } };
sheet.getRange("B2:M2").format.rowHeight = 24;
sheet.getRange("B3").values = [["Comparison"]];
sheet.getRange("A5").values = [["x"]];
sheet.getRange("B5").values = [["300-second time budget per case"]];
sheet.getRange("B5").format.font.bold = true;
sheet.getRange("B6").values = [["24 cases across 18 datasets. Both methods used the same inputs for each case."]];
sheet.getRange("B6").format.font.italic = true;

const fields = ["Dataset", "Balance", "Cargoes", "Variables", "CPLEX time (s)", "CPLEX profit ($)", "CPLEX status",
  "GA time (s)", "GA profit ($)", "GA gap", "Reference ($)", "GA stop"];
sheet.getRange("B7:M7").values = [fields];
const matrix = rows.map((row) => [
  String(row.dataset), String(row.balance).toLowerCase() === "true" ? "On" : "Off",
  number(row.cargoes), number(row.variables), number(row.cplex_solver_wall_s), number(row.cplex_profit),
  row.cplex_status, number(row.ga_wall_s), number(row.ga_profit), null, number(row.reference_profit),
  row.ga_stop,
]);
sheet.getRange(`B${first}:M${last}`).values = matrix;
for (let row = first; row <= last; row++) {
  sheet.getRange(`K${row}`).formulas = [[
    `=IF(OR(J${row}="",L${row}=""),"n.a.",IFERROR(MAX(0,(L${row}-J${row})/L${row}),"n.a."))`,
  ]];
}
const table = sheet.tables.add(`B7:M${last}`, true, "BenchmarkResults");
table.style = "TableStyleLight1";
table.showBandedRows = false;
table.showFilterButton = true;
sheet.getRange(`B${first}:M${last}`).format.rowHeight = 14;
sheet.getRange("B7:M7").format.rowHeight = 14;
sheet.getRange("B7:M7").format.horizontalAlignment = "center";
sheet.getRange("B7:M7").format.font.bold = true;
sheet.getRange("B7:M7").format.fill = "#F2F2F2";
sheet.getRange("F7:H7").format.fill = "#EAF1F5";
sheet.getRange("I7:K7").format.fill = "#DFEDF4";
sheet.getRange(`C${first}:C${last}`).format.horizontalAlignment = "center";
sheet.getRange(`H${first}:H${last}`).format.horizontalAlignment = "center";
sheet.getRange(`M${first}:M${last}`).format.horizontalAlignment = "center";

for (const col of ["D", "E", "F", "G", "I", "J", "K", "L"]) {
  sheet.getRange(`${col}${first}:${col}${last}`).format.horizontalAlignment = "right";
}
sheet.getRange(`D${first}:E${last}`).setNumberFormat("#,##0");
const seconds = "0.000";
const dollars = '"$"#,##0.00';
for (const col of ["F", "I"]) sheet.getRange(`${col}${first}:${col}${last}`).setNumberFormat(seconds);
for (const col of ["G", "J", "L"]) sheet.getRange(`${col}${first}:${col}${last}`).setNumberFormat(dollars);
sheet.getRange(`K${first}:K${last}`).setNumberFormat("0.00%");
sheet.getRange(`H${first}:H${last}`).conditionalFormats.add("containsText", {
  text: "Time limit", format: { fill: "#FCE9D8", font: { color: "#8B401C", bold: true } },
});
const firstScaled = first + rows.findIndex((row) => row.family === "Scaled");
sheet.getRange(`B${firstScaled}:M${firstScaled}`).format.borders = {
  top: { style: "thin", color: "#BACAD4" },
};
sheet.freezePanes.freezeRows(7);

sheet.getRange(`A${notesStart}`).values = [["x"]];
sheet.getRange(`B${notesStart}`).values = [["How to read the results"]];
sheet.getRange(`B${notesStart}`).format.font.bold = true;
sheet.getRange(`B${notesStart}:M${notesStart}`).format.fill = "#EAF1F5";
const notes = [
  "Wall times exclude result export. CPLEX timing also excludes OPL model generation. A value of 0.000 s is below timer resolution.",
  "S0–S5 use the repository’s GA settings with 100 individuals and 200 generations. The balanced GA uses LP-generated candidates.",
  "Scaled runs use eight individuals, seed 123 and one greedy start. Evolution can stop after eight generations without improvement.",
  "Reference profit comes from a certified CPLEX optimum or a feasible allocation that matches the weight-capacity upper bound.",
];
if (rows.some((row) => number(row.cplex_profit) === null)) {
  notes.push("A blank CPLEX profit means the solver had no reportable feasible allocation when it stopped.");
}
sheet.getRange(`B${notesStart + 1}:B${notesStart + notes.length}`).values = notes.map((line) => [line]);
sheet.getRange(`B${notesStart + 1}:M${notesStart + notes.length}`).format.rowHeight = 16;
sheet.getRange("A5").format.font.color = "#A7B9C4";
sheet.getRange(`A${notesStart}`).format.font.color = "#A7B9C4";

workbook.recalculate();
const gaps = sheet.getRange(`K${first}:K${last}`).values.flat();
for (const [i, row] of rows.entries()) {
  const expected = number(row.ga_gap_pct);
  if (expected === null ? gaps[i] !== "n.a." : !Number.isFinite(gaps[i]) || Math.abs(gaps[i] * 100 - expected) > 1e-7) {
    throw new Error(`Gap formula mismatch on ${row.case}`);
  }
}

const check = await workbook.inspect({
  kind: "table", range: `Comparison!B${last - 2}:M${last}`, include: "values,formulas", tableMaxRows: 3, tableMaxCols: 12,
});
console.log(check.ndjson);
const errorScan = await workbook.inspect({
  kind: "match", searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!",
  options: { useRegex: true, maxResults: 20 },
});
console.log(errorScan.ndjson);

const preview = await workbook.render({
  sheetName: "Comparison", range: `A1:M${notesStart + notes.length}`, scale: 1.1, format: "png",
});
await fs.writeFile(previewPath, new Uint8Array(await preview.arrayBuffer()));
await fs.mkdir(outputDir, { recursive: true });
const xlsx = await SpreadsheetFile.exportXlsx(workbook);
await xlsx.save(path.join(outputDir, "cplex-ga-five-minute-benchmark.xlsx"));
