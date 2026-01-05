from pymilvus import connections, utility
connections.connect(host="3.110.122.41", port="19530")
print(utility.get_server_version())

"""Deletes all the entries inside the collection"""
from pymilvus import connections, Collection

# Step 1: Connect to Milvus
connections.connect("default", host="3.110.122.41", port="19530")

# Step 2: Load the collection
collection_name = "Seigwerk"
collection = Collection(collection_name)
collection.load()

# Step 3: Delete all entries
collection.delete(expr="news_id >= 0")  # Assumes 'news_id' is the primary key and auto-incremented

# Step 4: Flush to make sure deletion is committed
collection.flush()

print(f"✅ All entries from collection '{collection_name}' have been deleted.")
