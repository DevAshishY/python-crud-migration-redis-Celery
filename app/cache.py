import redis  # Python client for Redis (= ioredis)

redis_client = redis.Redis(  # ONE connection for the whole app (like engine)
    host="localhost",  # Redis runs on this laptop
    port=6379,  # Redis default port
    db=0,  # Redis has 16 mini-DBs (0–15); use 0
    decode_responses=True,  # give back str, not bytes (b"...")
)

CACHE_TTL = 60  # keep cached data 60s = 1 minutes
LIST_KEY_PREFIX = "mini_dms:drivers:list"  # start of every list key (project:table:what)


def clear_drivers_list_cache():  # wipe the board 🧽
    for key in redis_client.scan_iter(f"{LIST_KEY_PREFIX}:*"):  # find every key starting with the prefix
        redis_client.delete(key)  # delete it
