CREATE TABLE IF NOT EXISTS sources (
 id INTEGER PRIMARY KEY,
 lang TEXT NOT NULL,
 kind TEXT NOT NULL CHECK(kind IN ('web','journal','paper','book')),
 title TEXT NOT NULL,
 body TEXT NOT NULL,
 UNIQUE(lang,kind,title)
);
CREATE INDEX IF NOT EXISTS by_language ON sources(lang);
CREATE VIRTUAL TABLE IF NOT EXISTS lookup USING fts5(title,body, tokenize='unicode61 remove_diacritics 0');
CREATE TRIGGER IF NOT EXISTS index_source AFTER INSERT ON sources BEGIN
 INSERT INTO lookup(rowid,title,body) VALUES(new.id,new.title,new.body);
END;
CREATE TRIGGER IF NOT EXISTS drop_source AFTER DELETE ON sources BEGIN
 DELETE FROM lookup WHERE rowid=old.id;
END;
CREATE TRIGGER IF NOT EXISTS edit_source AFTER UPDATE ON sources BEGIN
 UPDATE lookup SET title=new.title,body=new.body WHERE rowid=new.id;
END;
CREATE TABLE IF NOT EXISTS metadata(id INTEGER PRIMARY KEY,url TEXT,category TEXT);
CREATE TRIGGER IF NOT EXISTS remove_metadata AFTER DELETE ON sources BEGIN
 DELETE FROM metadata WHERE id=old.id;
END;
