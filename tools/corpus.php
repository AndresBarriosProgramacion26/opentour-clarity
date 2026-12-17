<?php
// Stream a four-column CSV (lang,kind,title,body) into a JSON import file.
if (PHP_SAPI !== 'cli') { http_response_code(404); exit; }
$keys = ['lang','kind','title','body'];
if (fgetcsv(STDIN, 0, ',', '"', '') !== $keys) throw new RuntimeException('Expected lang,kind,title,body');
$separator = '';
echo "[\n";
while (($row = fgetcsv(STDIN, 0, ',', '"', '')) !== false) {
    if (count($row) !== 4 || !preg_match('/^[a-z]{2}$/D', $row[0])
        || !in_array($row[1], ['web','journal','paper','book'], true) || trim($row[2]) === '' || trim($row[3]) === '') {
        throw new RuntimeException('Invalid source');
    }
    echo $separator, json_encode(array_combine($keys, $row), JSON_THROW_ON_ERROR | JSON_UNESCAPED_UNICODE);
    $separator = ",\n";
}
echo "\n]\n";
