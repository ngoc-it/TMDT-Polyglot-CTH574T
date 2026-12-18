using BookStore.Models.Code;
using BookStore.Models.Data;
using BookStore.Models.Service;
using Microsoft.AspNetCore.Authentication.Cookies;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.DependencyInjection.Extensions;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddHttpContextAccessor();

// 1. MySQL 8.0 Group Replication (tu dong chuyen sang PRIMARY moi khi PC1 tat)
var baseConnectionString = builder.Configuration.GetConnectionString("DefaultConnection")!;
var mysqlResolver = new MySqlClusterResolver(baseConnectionString);
builder.Services.AddSingleton(mysqlResolver);
var mysqlVersion = new MySqlServerVersion(new Version(8, 0, 46));
builder.Services.AddDbContext<AppDbContext>((sp, options) =>
{
    var activeConnStr = sp.GetRequiredService<MySqlClusterResolver>().ResolveActiveConnectionString();
    options.UseMySql(activeConnStr, mysqlVersion, mySqlOptions =>
    {
        mySqlOptions.EnableRetryOnFailure(maxRetryCount: 2, maxRetryDelay: TimeSpan.FromSeconds(1), errorNumbersToAdd: null);
    });
});

// 2. MongoDB Replica Set (rs0)
builder.Services.AddSingleton<MongoDbContext>();

// 3. Session & MVC
builder.Services.AddSession(cfg =>
{
    cfg.Cookie.Name = "bookStore";
    cfg.IdleTimeout = new TimeSpan(30, 00, 00, 0);
    cfg.Cookie.IsEssential = true;
});

builder.Services.AddControllersWithViews()
    .AddJsonOptions(options =>
    {
        options.JsonSerializerOptions.NumberHandling =
            System.Text.Json.Serialization.JsonNumberHandling.AllowReadingFromString;
    });
builder.Services.AddRazorPages();
builder.Services.AddAutoMapper(typeof(MappingProfile).Assembly);

// Cookie Auth tuong thich ca HTTP LAN / ZeroTier (http://10.179.137.150:5000)
builder.Services.AddAuthentication(CookieAuthenticationDefaults.AuthenticationScheme)
    .AddCookie(options =>
    {
        options.Cookie.HttpOnly = true;
        options.Cookie.SecurePolicy = CookieSecurePolicy.SameAsRequest;
        options.Cookie.SameSite = SameSiteMode.Lax;
        options.ExpireTimeSpan = TimeSpan.FromDays(30);
        options.LoginPath = "/account/login";
        options.AccessDeniedPath = "/account/accessdenied";
        options.SlidingExpiration = true;
    });

// 4. Repository & Polyglot Service DI
builder.Services.AddTransient<IDbContext, AppDbContext>();
builder.Services.TryAddSingleton<IHttpContextAccessor, HttpContextAccessor>();
builder.Services.AddScoped(typeof(IGenericRepository<>), typeof(GenericRepository<>));
builder.Services.AddScoped(typeof(IBaseService<>), typeof(BaseService<>));

// Ghi de RIENG 3 model phi cau truc sang MongoDB Replica Set (Polyglot Persistence)
builder.Services.AddScoped<IBaseService<BookReview>, MongoBaseService<BookReview>>();
builder.Services.AddScoped<IBaseService<Contact>, MongoBaseService<Contact>>();
builder.Services.AddScoped<IBaseService<News>, MongoBaseService<News>>();

builder.Services.AddScoped<IAuthService, AuthService>();
builder.Services.AddScoped<IUserConfig, UserConfig>();
builder.Services.AddScoped<IAdminService, AdminService>();
builder.Services.AddScoped<IBookService, BookService>();
builder.Services.AddScoped<ICartService, CartService>();

// 5. Transactional Outbox Background Worker
builder.Services.AddHostedService<OutboxBackgroundService>();

var app = builder.Build();

// Khoi tao CSDL MySQL + MongoDB va du lieu mau neu trong (tu dong dung nut MySQL PRIMARY dang song)
try
{
    var initialHost = mysqlResolver.ResolveActiveConnectionString();
    Console.WriteLine($"[INFO] MySQL Active Node: {mysqlResolver.ActiveHost}");
    await DbInitializer.SeedAsync(app.Services);
}
catch (Exception ex)
{
    Console.WriteLine($"[WARN] Bo qua DbInitializer.SeedAsync do CSDL chua san sang: {ex.Message}");
}

if (!app.Environment.IsDevelopment())
{
    app.UseExceptionHandler("/Home/Error");
    app.UseHsts();
}

app.UseStaticFiles();
app.UseRouting();
app.UseSession();
app.UseAuthentication();
app.UseAuthorization();
app.MapRazorPages();
app.MapControllers();

app.MapControllerRoute(
    name: "default",
    pattern: "{controller=Home}/{action=Index}/{id?}");

app.Run();
