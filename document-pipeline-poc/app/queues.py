from redis import Redis
from rq import Queue
from app.config import REDIS_URL

redis_conn = Redis.from_url(REDIS_URL)
extraction_queue = Queue("extraction", connection=redis_conn)
classification_queue = Queue("classification", connection=redis_conn)
