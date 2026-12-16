using BookStore.Constant;
using BookStore.Models.Data;
using BookStore.Models.Service;
using Microsoft.EntityFrameworkCore;
using MongoDB.Bson;
using MongoDB.Driver;
using static BookStore.Constant.Enumerations;

namespace BookStore.Models.Code
{
    public static class DbInitializer
    {
        public static async Task SeedAsync(IServiceProvider services)
        {
            using var scope = services.CreateScope();
            var db = scope.ServiceProvider.GetRequiredService<AppDbContext>();
            var mongo = scope.ServiceProvider.GetRequiredService<MongoDbContext>();

            // 1. Khoi tao bang MySQL (InnoDB + Foreign Keys + Covering Indexes)
            await db.Database.EnsureCreatedAsync();

            // 2. Seed Users (Admin + Customer)
            if (!await db.Users.AnyAsync())
            {
                var now = DateTime.Now;
                db.Users.AddRange(
                    new User
                    {
                        UserName = "admin",
                        FirstName = "Quan Tri",
                        LastName = "He Thong",
                        Email = "admin@ibookstore.vn",
                        Password = "123",
                        DienThoai = "0901000001",
                        RoleType = RoleEnum.Admin,
                        IsActive = true,
                        IsDelete = false,
                        CreatedDate = now,
                        UpdatedDate = now
                    },
                    new User
                    {
                        UserName = "nguyenvana",
                        FirstName = "Van A",
                        LastName = "Nguyen",
                        Email = "nguyenvana@gmail.com",
                        Password = "123",
                        DienThoai = "0901234567",
                        RoleType = RoleEnum.User,
                        IsActive = true,
                        IsDelete = false,
                        CreatedDate = now,
                        UpdatedDate = now
                    }
                );
                await db.SaveChangesAsync();
            }

            // 3. Seed Categories
            if (!await db.Categories.AnyAsync())
            {
                var now = DateTime.Now;
                db.Categories.AddRange(
                    new Category { CategoryCode = 101, CategoryName = "Cong nghe & CSDL", Description = "Sach khoa hoc may tinh, he co so du lieu phan tan", IsActive = true, CreatedDate = now, UpdatedDate = now },
                    new Category { CategoryCode = 102, CategoryName = "Kinh te & Quan tri", Description = "Sach kinh doanh, khoi nghiep, tai chinh", IsActive = true, CreatedDate = now, UpdatedDate = now },
                    new Category { CategoryCode = 103, CategoryName = "Van hoc & Ky nang", Description = "Tieu thuyet kinh dien va phat trien ban than", IsActive = true, CreatedDate = now, UpdatedDate = now }
                );
                await db.SaveChangesAsync();
            }

            // 4. Seed Deliveries
            if (!await db.Deliveries.AnyAsync())
            {
                var now = DateTime.Now;
                db.Deliveries.AddRange(
                    new Delivery { DeliveryCode = 1, DeliveryName = "Giao hang tieu chuan", Cost = 25000, IsActive = true, CreatedDate = now, UpdatedDate = now },
                    new Delivery { DeliveryCode = 2, DeliveryName = "Giao hang hoa toc", Cost = 45000, IsActive = true, CreatedDate = now, UpdatedDate = now }
                );
                await db.SaveChangesAsync();
            }

            // 5. Seed Vouchers
            if (!await db.Vouchers.AnyAsync())
            {
                var now = DateTime.Now;
                db.Vouchers.Add(new Voucher
                {
                    VoucherCode = "BOOK2026",
                    VoucherName = "Giam 20.000d cho don tu 150.000d",
                    Quantity = 100,
                    UsedNumber = 0,
                    Discount = 20000,
                    MinAmount = 150000,
                    IsActive = true,
                    CreatedDate = now,
                    UpdatedDate = now
                });
                await db.SaveChangesAsync();
            }

            // 6. Seed Books
            if (!await db.Books.AnyAsync())
            {
                var cats = await db.Categories.OrderBy(c => c.Id).ToListAsync();
                int catTech = cats[0].Id;
                int catBiz = cats.Count > 1 ? cats[1].Id : catTech;
                int catLit = cats.Count > 2 ? cats[2].Id : catTech;
                var now = DateTime.Now;

                db.Books.AddRange(
                    new Book
                    {
                        BookId = "BK-DDIA-01",
                        BookName = "Designing Data-Intensive Applications",
                        BookImage = "03761b4d-87e4-4a3e-abbc-898eff4ab228.jpg",
                        InfoImage = "03761b4d-87e4-4a3e-abbc-898eff4ab228.jpg",
                        Author = "Martin Kleppmann",
                        Publisher = "O'Reilly Media",
                        CategoryId = catTech,
                        CategoryName = cats[0].CategoryName,
                        Quantity = 40,
                        SoldQuantity = 12,
                        Price = 650000,
                        PriceDiscount = 590000,
                        Description = "Cuon sach kinh dien ve kien truc he thong du lieu phan tan, Replication, Consensus va CAP.",
                        IsActive = true,
                        CreatedDate = now,
                        UpdatedDate = now
                    },
                    new Book
                    {
                        BookId = "BK-SQL-02",
                        BookName = "High Performance MySQL (4th Edition)",
                        BookImage = "03bafe22-a78b-4e5e-9691-472fe945ca7e.jpg",
                        InfoImage = "03bafe22-a78b-4e5e-9691-472fe945ca7e.jpg",
                        Author = "Silvia Botros & Jeremy Tinley",
                        Publisher = "O'Reilly Media",
                        CategoryId = catTech,
                        CategoryName = cats[0].CategoryName,
                        Quantity = 35,
                        SoldQuantity = 9,
                        Price = 540000,
                        PriceDiscount = 490000,
                        Description = "Toi uu hoa truy van, chi muc bao phu, InnoDB locking va MySQL Group Replication.",
                        IsActive = true,
                        CreatedDate = now,
                        UpdatedDate = now
                    },
                    new Book
                    {
                        BookId = "BK-MONGO-03",
                        BookName = "MongoDB: The Definitive Guide",
                        BookImage = "0a30b0fe-8475-4432-b679-29c9d01b9a4b.jpg",
                        InfoImage = "0a30b0fe-8475-4432-b679-29c9d01b9a4b.jpg",
                        Author = "Shannon Bradshaw",
                        Publisher = "O'Reilly Media",
                        CategoryId = catTech,
                        CategoryName = cats[0].CategoryName,
                        Quantity = 28,
                        SoldQuantity = 7,
                        Price = 480000,
                        PriceDiscount = 450000,
                        Description = "Thiet ke document, Aggregation Pipeline, Replica Set va Sharding tren MongoDB.",
                        IsActive = true,
                        CreatedDate = now,
                        UpdatedDate = now
                    },
                    new Book
                    {
                        BookId = "BK-BIZ-04",
                        BookName = "Nha Gia Kim",
                        BookImage = "23a2e7d3-f9c2-4951-bf62-067fda5e46b0.jpg",
                        InfoImage = "23a2e7d3-f9c2-4951-bf62-067fda5e46b0.jpg",
                        Author = "Paulo Coelho",
                        Publisher = "NXB Hoi Nha Van",
                        CategoryId = catLit,
                        CategoryName = cats.Count > 2 ? cats[2].CategoryName : cats[0].CategoryName,
                        Quantity = 50,
                        SoldQuantity = 25,
                        Price = 95000,
                        PriceDiscount = 79000,
                        Description = "Tac pham van hoc kinh dien ban chay toan cau.",
                        IsActive = true,
                        CreatedDate = now,
                        UpdatedDate = now
                    },
                    new Book
                    {
                        BookId = "BK-BIZ-05",
                        BookName = "Tu Tot Den Vi Dai (Good to Great)",
                        BookImage = "25461649-ff8d-49c1-97f2-3dc4233d6b7c.jpg",
                        InfoImage = "25461649-ff8d-49c1-97f2-3dc4233d6b7c.jpg",
                        Author = "Jim Collins",
                        Publisher = "NXB Tre",
                        CategoryId = catBiz,
                        CategoryName = cats.Count > 1 ? cats[1].CategoryName : cats[0].CategoryName,
                        Quantity = 30,
                        SoldQuantity = 15,
                        Price = 165000,
                        PriceDiscount = 145000,
                        Description = "Nghien cuu ve cach cac doanh nghiep but pha ben vung.",
                        IsActive = true,
                        CreatedDate = now,
                        UpdatedDate = now
                    }
                );
                await db.SaveChangesAsync();
            }

            // 7. Seed MongoDB (book_reviews kem mang anh & replies, news, book_catalog_view)
            try
            {
                mongo.EnsureIndexes();
                var reviewService = scope.ServiceProvider.GetRequiredService<IBaseService<BookReview>>();
                var newsService = scope.ServiceProvider.GetRequiredService<IBaseService<News>>();

                var firstBook = await db.Books.OrderBy(b => b.Id).FirstOrDefaultAsync();
                if (firstBook != null && await reviewService.Count(r => r.Id > 0) == 0)
                {
                    await reviewService.Insert(new BookReview
                    {
                        BookId = firstBook.Id,
                        UserId = 2,
                        UserName = "Nguyen Van A",
                        Rating = 5,
                        Comment = "Sach trinh bay rat sau ve Replication, Paxos va CAP. Rat huu ich cho hoc phan CSDL nang cao.",
                        Status = ApproveStatus.Approve,
                        Images = new List<string>
                        {
                            "/uploads/03761b4d-87e4-4a3e-abbc-898eff4ab228.jpg"
                        },
                        Replies = new List<ReviewReply>
                        {
                            new ReviewReply
                            {
                                Sender = "IBookStore Official",
                                Comment = "Cam on ban da danh gia 5 sao cho cuon sach!",
                                RepliedAt = DateTime.UtcNow
                            }
                        }
                    });
                }

                if (await newsService.Count(n => n.Id > 0) == 0)
                {
                    await newsService.Insert(new News
                    {
                        Title = "Ra mat he thong IBookStore phan tan da mo hinh MySQL + MongoDB",
                        Summary = "Ung dung Polyglot Persistence ket hop MySQL Group Replication va MongoDB Replica Set.",
                        Content = "He thong IBookStore luu tru don hang va thanh toan ACID tren MySQL 8.0 Group Replication, dong thoi luu danh gia, hinh anh va tin tuc tren MongoDB Replica Set.",
                        NewsImage = "2e699aab-9884-4887-8741-a4623ca4f272.jpg"
                    });
                }

                // Sync initial catalog view
                var allBooks = await db.Books.ToListAsync();
                foreach (var b in allBooks)
                {
                    var filter = Builders<BsonDocument>.Filter.Eq("_id", b.Id);
                    var update = Builders<BsonDocument>.Update
                        .SetOnInsert("total_sold", b.SoldQuantity)
                        .Set("book_name", b.BookName)
                        .Set("price", b.Price)
                        .Set("last_synced_at", DateTime.UtcNow);
                    await mongo.CatalogView.UpdateOneAsync(filter, update, new UpdateOptions { IsUpsert = true });
                }
            }
            catch
            {
                // Cho phep seed MySQL thanh cong ke ca khi MongoDB tam mat ket noi
            }
        }
    }
}
