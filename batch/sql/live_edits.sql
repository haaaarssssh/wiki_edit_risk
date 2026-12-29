-- Turn each Kafka message (JSON text) into columns.
WITH messages AS (
    SELECT FROM_JSON(
        CAST(value AS STRING),
        -- Only the fields we need. `old` is missing for new pages, and becomes NULL.
        'meta STRUCT<id: STRING, dt: STRING>,
         timestamp BIGINT, user STRING, title STRING, namespace INT,
         bot BOOLEAN, minor BOOLEAN,
         length STRUCT<old: BIGINT, new: BIGINT>,
         revision STRUCT<new: BIGINT>'
    ) AS event
    FROM kafka_messages
)
SELECT
    event.meta.id AS event_id,
    CAST(event.meta.dt AS TIMESTAMP) AS event_time,
    event.revision.new AS revision_id,
    TIMESTAMP_SECONDS(event.timestamp) AS edited_at,
    event.user AS user_name,
    event.title AS page_title,
    event.namespace AS page_namespace,
    event.bot AS is_bot,
    event.minor AS is_minor,
    event.length.new AS text_bytes,
    event.length.new - COALESCE(event.length.old, 0) AS bytes_changed
FROM messages
