CREATE TABLE atlas_events(tenant String,event String,id String,revision UInt64,observed String) ENGINE=ReplacingMergeTree ORDER BY (tenant,event);
SELECT tenant,substring(observed,1,10),count() FROM atlas_events FINAL GROUP BY 1,2;
