using BookStore.Models.Data;
using MongoDB.Bson;
using MongoDB.Driver;

namespace BookStore.Models.Code
{
    public class MongoDbSettings
    {
        public string ConnectionString { get; set; } = "mongodb://127.0.0.1:27017/";
        public string DatabaseName { get; set; } = "ecommerce_nosql";
    }

    /// <summary>
    /// MongoDB Replica Set Context (rs0)
    /// Dam nhiem du lieu phi cau truc/ban cau truc: book_reviews (kem anh & replies), contacts, news, book_catalog_view.
    /// </summary>
    public class MongoDbContext
    {
        public IMongoClient Client { get; }
        public IMongoDatabase Database { get; }

        public MongoDbContext(IConfiguration configuration)
        {
            var settings = configuration.GetSection("MongoDb").Get<MongoDbSettings>() ?? new MongoDbSettings();
            var mongoUrl = new MongoUrl(settings.ConnectionString);
            var clientSettings = MongoClientSettings.FromUrl(mongoUrl);
            clientSettings.ServerSelectionTimeout = TimeSpan.FromSeconds(3);
            clientSettings.ConnectTimeout = TimeSpan.FromSeconds(3);

            Client = new MongoClient(clientSettings);
            Database = Client.GetDatabase(settings.DatabaseName);
        }

        public IMongoCollection<BookReview> BookReviews => Database.GetCollection<BookReview>("book_reviews");
        public IMongoCollection<Contact> Contacts => Database.GetCollection<Contact>("contacts");
        public IMongoCollection<News> News => Database.GetCollection<News>("news");
        public IMongoCollection<BsonDocument> CatalogView => Database.GetCollection<BsonDocument>("book_catalog_view");
        public IMongoCollection<BsonDocument> Counters => Database.GetCollection<BsonDocument>("_counters");

        public void EnsureIndexes()
        {
            try
            {
                BookReviews.Indexes.CreateMany(new[]
                {
                    new CreateIndexModel<BookReview>(
                        Builders<BookReview>.IndexKeys
                            .Ascending(r => r.BookId)
                            .Descending(r => r.Rating)
                            .Descending(r => r.CreatedDate),
                        new CreateIndexOptions { Name = "idx_book_reviews_covering" }
                    ),
                    new CreateIndexModel<BookReview>(
                        Builders<BookReview>.IndexKeys.Ascending(r => r.UserId),
                        new CreateIndexOptions { Name = "idx_book_reviews_user" }
                    )
                });

                News.Indexes.CreateOne(
                    new CreateIndexModel<News>(
                        Builders<News>.IndexKeys.Descending(n => n.CreatedDate),
                        new CreateIndexOptions { Name = "idx_news_created" }
                    )
                );

                Contacts.Indexes.CreateOne(
                    new CreateIndexModel<Contact>(
                        Builders<Contact>.IndexKeys.Descending(c => c.CreatedDate),
                        new CreateIndexOptions { Name = "idx_contacts_created" }
                    )
                );
            }
            catch
            {
                // Cho phep ung dung khoi dong du MongoDB dang failover (Fallback)
            }
        }
    }
}
