using System.Text;
using System.Threading.RateLimiting;
using Microsoft.AspNetCore.Authentication.JwtBearer;
using Microsoft.AspNetCore.RateLimiting;
using Microsoft.EntityFrameworkCore;
using Microsoft.IdentityModel.Tokens;
using SmartLifePlanner.Data;
using SmartLifePlanner.Models;
using SmartLifePlanner.Services.AI;

var builder = WebApplication.CreateBuilder(args);

// ==========================================
// 1. DATABASE SQL SERVER
// ==========================================

var connectionString =
    builder.Configuration.GetConnectionString("DefaultConnection")
    ?? throw new InvalidOperationException(
        "Chưa cấu hình kết nối SQL Server."
    );

builder.Services.AddDbContext<LifeSmartDbContext>(options =>
    options.UseSqlServer(connectionString));

// ==========================================
// 2. JWT AUTHENTICATION
// ==========================================

var jwtKey = builder.Configuration["Jwt:Key"]
    ?? throw new InvalidOperationException(
        "Chưa cấu hình khóa JWT."
    );

var jwtIssuer = builder.Configuration["Jwt:Issuer"]
    ?? throw new InvalidOperationException(
        "Chưa cấu hình JWT Issuer."
    );

var jwtAudience = builder.Configuration["Jwt:Audience"]
    ?? throw new InvalidOperationException(
        "Chưa cấu hình JWT Audience."
    );

var keyBytes = Encoding.UTF8.GetBytes(jwtKey);

if (keyBytes.Length < 32)
{
    throw new InvalidOperationException(
        "Khóa JWT phải có độ dài tối thiểu 256-bit."
    );
}

builder.Services.AddAuthentication(options =>
{
    options.DefaultAuthenticateScheme =
        JwtBearerDefaults.AuthenticationScheme;

    options.DefaultChallengeScheme =
        JwtBearerDefaults.AuthenticationScheme;
})
.AddJwtBearer(options =>
{
    options.RequireHttpsMetadata = true;
    options.SaveToken = false;

    options.TokenValidationParameters =
        new TokenValidationParameters
        {
            ValidateIssuerSigningKey = true,

            IssuerSigningKey =
                new SymmetricSecurityKey(keyBytes),

            ValidateIssuer = true,
            ValidIssuer = jwtIssuer,

            ValidateAudience = true,
            ValidAudience = jwtAudience,

            ValidateLifetime = true,
            RequireExpirationTime = true,
            RequireSignedTokens = true,

            ValidAlgorithms = new[]
            {
                SecurityAlgorithms.HmacSha256
            },

            ClockSkew = TimeSpan.Zero
        };
});

builder.Services.AddAuthorization();
builder.Services.AddMemoryCache();

// ==========================================
// 3. RATE LIMITING
// ==========================================

builder.Services.AddRateLimiter(options =>
{
    options.RejectionStatusCode =
        StatusCodes.Status429TooManyRequests;

    // Giới hạn đăng nhập
    options.AddPolicy("login", context =>
        RateLimitPartition.GetFixedWindowLimiter(
            partitionKey:
                context.Connection.RemoteIpAddress?.ToString()
                ?? "unknown",

            factory: _ => new FixedWindowRateLimiterOptions
            {
                PermitLimit = 10,
                Window = TimeSpan.FromMinutes(1),
                QueueLimit = 0,
                AutoReplenishment = true
            }
        ));

    // Giới hạn gửi OTP
    options.AddPolicy("otp", context =>
        RateLimitPartition.GetFixedWindowLimiter(
            partitionKey:
                context.Connection.RemoteIpAddress?.ToString()
                ?? "unknown",

            factory: _ => new FixedWindowRateLimiterOptions
            {
                PermitLimit = 5,
                Window = TimeSpan.FromMinutes(10),
                QueueLimit = 0,
                AutoReplenishment = true
            }
        ));

    // Giới hạn yêu cầu AI
    options.AddPolicy("ai", context =>
        RateLimitPartition.GetFixedWindowLimiter(
            partitionKey:
                context.User.FindFirst(
                    System.Security.Claims.ClaimTypes.NameIdentifier
                )?.Value
                ?? context.Connection.RemoteIpAddress?.ToString()
                ?? "unknown",

            factory: _ => new FixedWindowRateLimiterOptions
            {
                PermitLimit = 10,
                Window = TimeSpan.FromMinutes(1),
                QueueLimit = 0,
                AutoReplenishment = true
            }
        ));
});

// ==========================================
// 4. MVC VÀ RAZOR PAGES
// ==========================================

builder.Services.AddControllersWithViews();
builder.Services.AddRazorPages();

// ==========================================
// 5. HTTP CLIENT
// ==========================================

builder.Services.AddHttpClient();

// ==========================================
// 6. MACHINE LEARNING SERVICE - PORT 8000
// ==========================================

builder.Services.AddScoped<AiDataService>();

builder.Services.AddHttpClient<
    IAiModelClient,
    AiModelClient>((services, client) =>
    {
        var configuration =
            services.GetRequiredService<IConfiguration>();

        var baseUrl =
            configuration["AiService:BaseUrl"]
            ?? "http://127.0.0.1:8000/";

        client.BaseAddress = new Uri(baseUrl);

        client.Timeout = TimeSpan.FromSeconds(30);
    });

// ==========================================
// 7. WEIGHT PREDICTION SERVICE
// ==========================================

builder.Services.AddHttpClient<AiPredictionService>(
    (services, client) =>
    {
        var configuration =
            services.GetRequiredService<IConfiguration>();

        var baseUrl =
            configuration["AiService:BaseUrl"]
            ?? "http://127.0.0.1:8000/";

        client.BaseAddress = new Uri(baseUrl);

        client.Timeout = TimeSpan.FromSeconds(30);
    });

// ==========================================
// 8. DATA MINING SERVICE
// ==========================================

builder.Services.AddHttpClient<AiMiningService>(
    (services, client) =>
    {
        var configuration =
            services.GetRequiredService<IConfiguration>();

        var baseUrl =
            configuration["AiService:BaseUrl"]
            ?? "http://127.0.0.1:8000/";

        client.BaseAddress = new Uri(baseUrl);

        client.Timeout = TimeSpan.FromSeconds(30);
    });

// ==========================================
// 9. GENERATIVE AI SERVICE - PORT 8001
// ==========================================

builder.Services.AddHttpClient(
    "GenerativeAI",
    (services, client) =>
    {
        var configuration =
            services.GetRequiredService<IConfiguration>();

        var baseUrl =
            configuration["GenerativeAiService:BaseUrl"]
            ?? "http://127.0.0.1:8001/";

        var timeout =
            configuration.GetValue<int>(
                "GenerativeAiService:TimeoutSeconds",
                90
            );

        client.BaseAddress = new Uri(baseUrl);

        client.Timeout = TimeSpan.FromSeconds(timeout);
    });

// ==========================================
// 10. BUILD APPLICATION
// ==========================================

var app = builder.Build();

// ==========================================
// 11. DATABASE INITIALIZATION
// ==========================================

if (app.Environment.IsDevelopment())
{
    using var scope = app.Services.CreateScope();

    var services = scope.ServiceProvider;

    try
    {
        var context =
            services.GetRequiredService<LifeSmartDbContext>();

        DbInitializer.Initialize(context);
    }
    catch (Exception ex)
    {
        var logger =
            services.GetRequiredService<ILogger<Program>>();

        logger.LogError(
            ex,
            "Lỗi khi tự động khởi tạo dữ liệu."
        );

        throw;
    }
}

// ==========================================
// 12. SECURITY MIDDLEWARE
// ==========================================

if (!app.Environment.IsDevelopment())
{
    app.UseHsts();
}

app.UseHttpsRedirection();

app.UseStaticFiles();

app.UseRouting();

app.UseAuthentication();

app.UseRateLimiter();

app.UseAuthorization();

// ==========================================
// 13. ROUTING
// ==========================================

app.MapControllerRoute(
    name: "default",
    pattern: "{controller=Home}/{action=Index}/{id?}");

app.MapRazorPages();

app.MapControllers();

// ==========================================
// 14. RUN APPLICATION
// ==========================================

app.Run();