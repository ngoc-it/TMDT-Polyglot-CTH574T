using BookStore.Models.Data;
using Microsoft.EntityFrameworkCore;

namespace BookStore.Models.Code
{
    /// <summary>
    /// MySQL 8.0 Group Replication Context (InnoDB + Foreign Keys + Covering Indexes)
    /// Dam nhiem du lieu giao dich ACID: Users, Categories, Books, Vouchers, Carts, Orders, OrderDetails, Deliveries, Payments, OutboxEvents.
    /// Luu y: BookReviews, Contacts, News duoc tach sang MongoDB Replica Set (Polyglot Persistence).
    /// </summary>
    public class AppDbContext : DbContext, IDbContext
    {
        public AppDbContext(DbContextOptions<AppDbContext> options) : base(options)
        {
        }

        public DbSet<User> Users { get; set; }
        public DbSet<Category> Categories { get; set; }
        public DbSet<Book> Books { get; set; }
        public DbSet<Voucher> Vouchers { get; set; }
        public DbSet<Order> Orders { get; set; }
        public DbSet<OrderDetail> OrderDetails { get; set; }
        public DbSet<Cart> Carts { get; set; }
        public DbSet<Delivery> Deliveries { get; set; }
        public DbSet<Payment> Payments { get; set; }
        public DbSet<OutboxEvent> OutboxEvents { get; set; }

        protected override void OnModelCreating(ModelBuilder modelBuilder)
        {
            base.OnModelCreating(modelBuilder);

            // 1. Users
            modelBuilder.Entity<User>(e =>
            {
                e.HasIndex(u => u.UserName).IsUnique().HasDatabaseName("idx_users_username");
                e.HasIndex(u => u.Email).HasDatabaseName("idx_users_email");
            });

            // 2. Categories
            modelBuilder.Entity<Category>(e =>
            {
                e.HasIndex(c => c.CategoryCode).HasDatabaseName("idx_categories_code");
            });

            // 3. Books (Covering index cho loc trang thai + danh muc + id, FK -> Categories)
            modelBuilder.Entity<Book>(e =>
            {
                e.HasIndex(b => new { b.IsActive, b.CategoryId, b.Id }).HasDatabaseName("idx_books_active_cat_id");
                e.HasIndex(b => b.BookId).IsUnique().HasDatabaseName("idx_books_code");
                e.HasOne<Category>()
                    .WithMany()
                    .HasForeignKey(b => b.CategoryId)
                    .OnDelete(DeleteBehavior.Restrict);
            });

            // 4. Carts (FK -> Users, Books)
            modelBuilder.Entity<Cart>(e =>
            {
                e.HasIndex(c => new { c.UserId, c.BookId }).HasDatabaseName("idx_carts_user_book");
                e.HasOne<User>().WithMany().HasForeignKey(c => c.UserId).OnDelete(DeleteBehavior.Cascade);
                e.HasOne<Book>().WithMany().HasForeignKey(c => c.BookId).OnDelete(DeleteBehavior.Cascade);
            });

            // 5. Orders (Composite index cho lich su don hang, FK -> Users, Deliveries)
            modelBuilder.Entity<Order>(e =>
            {
                e.HasIndex(o => new { o.UserId, o.CreatedDate }).HasDatabaseName("idx_orders_user_created");
                e.HasIndex(o => o.OrderCode).IsUnique().HasDatabaseName("idx_orders_code");
                e.HasOne<User>().WithMany().HasForeignKey(o => o.UserId).OnDelete(DeleteBehavior.Restrict);
                e.HasOne<Delivery>().WithMany().HasForeignKey(o => o.DeliveryId).OnDelete(DeleteBehavior.Restrict);
            });

            // 6. OrderDetails (FK -> Orders, Books)
            modelBuilder.Entity<OrderDetail>(e =>
            {
                e.HasIndex(od => od.OrderId).HasDatabaseName("idx_orderdetails_order_id");
                e.HasIndex(od => od.BookId).HasDatabaseName("idx_orderdetails_book_id");
                e.HasOne<Order>().WithMany().HasForeignKey(od => od.OrderId).OnDelete(DeleteBehavior.Cascade);
                e.HasOne<Book>().WithMany().HasForeignKey(od => od.BookId).OnDelete(DeleteBehavior.Restrict);
            });

            // 7. Payments (FK -> Orders, Unique TransactionCode)
            modelBuilder.Entity<Payment>(e =>
            {
                e.HasIndex(p => p.OrderId).HasDatabaseName("idx_payments_order_id");
                e.HasIndex(p => p.TransactionCode).IsUnique().HasDatabaseName("idx_payments_txn_code");
                e.HasOne<Order>().WithMany().HasForeignKey(p => p.OrderId).OnDelete(DeleteBehavior.Cascade);
            });

            // 8. OutboxEvents (Index chuyen biet cho FOR UPDATE SKIP LOCKED polling)
            modelBuilder.Entity<OutboxEvent>(e =>
            {
                e.HasIndex(o => new { o.Status, o.RetryCount, o.CreatedAt }).HasDatabaseName("idx_outbox_poll_status_retry");
            });
        }
    }
}
