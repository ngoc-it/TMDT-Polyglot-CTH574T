using System.Linq.Expressions;
using BookStore.Models.Code;
using BookStore.Models.Data;
using MongoDB.Bson;
using MongoDB.Driver;

namespace BookStore.Models.Service
{
    /// <summary>
    /// Generic MongoDB Service cai dat IBaseService<T> cho BookReview, Contact, News.
    /// Giu nguyen toan bo Controller va View cua IBookStore nhung luu tru 100% tren MongoDB Replica Set (rs0).
    /// </summary>
    public class MongoBaseService<T> : IBaseService<T> where T : BaseData
    {
        private readonly IMongoCollection<T> _collection;
        private readonly IMongoCollection<BsonDocument> _counters;
        private readonly string _collectionName;
        private readonly ILogger<MongoBaseService<T>> _logger;

        public MongoBaseService(MongoDbContext mongoContext, ILogger<MongoBaseService<T>> logger)
        {
            _logger = logger;
            _collectionName = ResolveCollectionName();
            _collection = mongoContext.Database.GetCollection<T>(_collectionName);
            _counters = mongoContext.Counters;
        }

        private static string ResolveCollectionName()
        {
            var typeName = typeof(T).Name;
            return typeName switch
            {
                nameof(BookReview) => "book_reviews",
                nameof(Contact) => "contacts",
                nameof(News) => "news",
                _ => typeName.ToLowerInvariant() + "s"
            };
        }

        private async Task<int> GetNextIdAsync()
        {
            var filter = Builders<BsonDocument>.Filter.Eq("_id", _collectionName);
            var update = Builders<BsonDocument>.Update.Inc("seq", 1);
            var options = new FindOneAndUpdateOptions<BsonDocument>
            {
                IsUpsert = true,
                ReturnDocument = ReturnDocument.After
            };
            var doc = await _counters.FindOneAndUpdateAsync(filter, update, options);
            return doc["seq"].AsInt32;
        }

        public IQueryable<T> GetDbSet()
        {
            try
            {
                return _collection.Find(Builders<T>.Filter.Empty).ToList().AsQueryable();
            }
            catch (Exception ex)
            {
                _logger.LogWarning(ex, "MongoDB fallback on GetDbSet for {Collection}", _collectionName);
                return Enumerable.Empty<T>().AsQueryable();
            }
        }

        public List<T> GetAll()
        {
            try
            {
                return _collection.Find(Builders<T>.Filter.Empty).ToList();
            }
            catch (Exception ex)
            {
                _logger.LogWarning(ex, "MongoDB fallback on GetAll for {Collection}", _collectionName);
                return new List<T>();
            }
        }

        public async Task<T> GetEntityById(int id)
        {
            try
            {
                var filter = Builders<T>.Filter.Eq(x => x.Id, id);
                return await _collection.Find(filter).FirstOrDefaultAsync();
            }
            catch (Exception ex)
            {
                _logger.LogWarning(ex, "MongoDB fallback on GetEntityById({Id}) for {Collection}", id, _collectionName);
                return default!;
            }
        }

        public async Task<T> Get(Expression<Func<T, bool>> expresstion)
        {
            try
            {
                var list = await _collection.Find(Builders<T>.Filter.Empty).ToListAsync();
                return list.AsQueryable().FirstOrDefault(expresstion)!;
            }
            catch (Exception ex)
            {
                _logger.LogWarning(ex, "MongoDB fallback on Get for {Collection}", _collectionName);
                return default!;
            }
        }

        public async Task<List<T>> GetList(Expression<Func<T, bool>> expresstion)
        {
            try
            {
                var list = await _collection.Find(Builders<T>.Filter.Empty).ToListAsync();
                return list.AsQueryable().Where(expresstion).ToList();
            }
            catch (Exception ex)
            {
                _logger.LogWarning(ex, "MongoDB fallback on GetList for {Collection}", _collectionName);
                return new List<T>();
            }
        }

        public async Task<bool> Exist(Expression<Func<T, bool>> expresstion)
        {
            var list = await GetList(expresstion);
            return list.Any();
        }

        public async Task<int> Count(Expression<Func<T, bool>> expresstion)
        {
            var list = await GetList(expresstion);
            return list.Count;
        }

        public async Task Insert(T entity)
        {
            if (entity.Id <= 0)
            {
                entity.Id = await GetNextIdAsync();
            }
            if (entity.CreatedDate == default)
            {
                entity.CreatedDate = DateTime.Now;
            }
            entity.UpdatedDate = DateTime.Now;
            await _collection.InsertOneAsync(entity);
        }

        public async Task InsertMulti(List<T> entities)
        {
            if (entities == null || entities.Count == 0) return;
            foreach (var entity in entities)
            {
                if (entity.Id <= 0) entity.Id = await GetNextIdAsync();
                if (entity.CreatedDate == default) entity.CreatedDate = DateTime.Now;
                entity.UpdatedDate = DateTime.Now;
            }
            await _collection.InsertManyAsync(entities);
        }

        public async Task Update(T entity)
        {
            entity.UpdatedDate = DateTime.Now;
            var filter = Builders<T>.Filter.Eq(x => x.Id, entity.Id);
            await _collection.ReplaceOneAsync(filter, entity, new ReplaceOptions { IsUpsert = false });
        }

        public async Task Delete(int id)
        {
            var filter = Builders<T>.Filter.Eq(x => x.Id, id);
            await _collection.DeleteOneAsync(filter);
        }
    }
}
