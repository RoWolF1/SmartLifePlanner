using System.IdentityModel.Tokens.Jwt;
using System.Security.Claims;
using System.Security.Cryptography;
using System.Text;
using System.Net;
using System.Net.Mail;
using System.ComponentModel.DataAnnotations;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.RateLimiting;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Caching.Memory;
using Microsoft.IdentityModel.Tokens;
using SmartLifePlanner.Models;

namespace SmartLifePlanner.Controllers
{
    // ==========================================
    // 1. DATA TRANSFER OBJECTS
    // ==========================================

    public class RegisterDto
    {
        public string FullName { get; set; } = string.Empty;
        public string Email { get; set; } = string.Empty;
        public string Password { get; set; } = string.Empty;
        public string Gender { get; set; } = "Nam";
        public int Age { get; set; } = 20;
        public double Height { get; set; }
        public double Weight { get; set; }
        public string ActivityLevel { get; set; } = "Vận động vừa";
        public string Goal { get; set; } = "Duy trì";
    }

    public class LoginDto
    {
        public string Email { get; set; } = string.Empty;
        public string Password { get; set; } = string.Empty;
    }

    public class ForgotPasswordDto
    {
        public string Email { get; set; } = string.Empty;
    }

    public class ResetPasswordDto
    {
        public string Email { get; set; } = string.Empty;
        public string Otp { get; set; } = string.Empty;
        public string NewPassword { get; set; } = string.Empty;
    }

    // ==========================================
    // 2. AUTH CONTROLLER
    // ==========================================

    [ApiController]
    [Route("api/[controller]")]
    public class AuthController : ControllerBase
    {
        private readonly LifeSmartDbContext _context;
        private readonly IConfiguration _config;
        private readonly IMemoryCache _cache;
        private readonly ILogger<AuthController> _logger;

        private static readonly object OtpLock = new();

        private const int OtpExpiryMinutes = 10;
        private const int MaxOtpAttempts = 5;
        private const int OtpCooldownSeconds = 60;

        private sealed class OtpRecord
        {
            public required byte[] Hash { get; init; }

            public DateTime ExpireAt { get; init; }

            public int FailedAttempts { get; set; }
        }

        public AuthController(
            LifeSmartDbContext context,
            IConfiguration config,
            IMemoryCache cache,
            ILogger<AuthController> logger)
        {
            _context = context;
            _config = config;
            _cache = cache;
            _logger = logger;
        }

        // ==========================================
        // 3. VALIDATION HELPERS
        // ==========================================

        private static string NormalizeEmail(string? email)
        {
            return (email ?? string.Empty)
                .Trim()
                .ToLowerInvariant();
        }

        private static bool IsValidEmail(string email)
        {
            return email.Length <= 254
                && new EmailAddressAttribute().IsValid(email)
                && MailAddress.TryCreate(email, out var address)
                && address.Address == email;
        }

        private static bool IsValidPassword(string? password)
        {
            return !string.IsNullOrWhiteSpace(password)
                && password.Length >= 8
                && Encoding.UTF8.GetByteCount(password) <= 72;
        }

        private static bool IsValidActivity(string activity)
        {
            return activity is
                "Ít vận động" or
                "Vận động nhẹ" or
                "Vận động vừa" or
                "Vận động nhiều" or
                "Rất nhiều";
        }

        private static bool IsValidGoal(string goal)
        {
            return goal is
                "Giảm cân" or
                "Tăng cân" or
                "Duy trì";
        }

        // ==========================================
        // 4. HEALTH CALCULATION HELPERS
        // ==========================================

        private static double CalculateBmr(
            string gender,
            int age,
            double height,
            double weight)
        {
            return gender == "Nam"
                ? 10 * weight + 6.25 * height - 5 * age + 5
                : 10 * weight + 6.25 * height - 5 * age - 161;
        }

        private static double GetActivityFactor(string activity)
        {
            return activity switch
            {
                "Ít vận động" => 1.20,
                "Vận động nhẹ" => 1.375,
                "Vận động vừa" => 1.55,
                "Vận động nhiều" => 1.725,
                "Rất nhiều" => 1.90,
                _ => 1.55
            };
        }

        private static int CalculateTargetCalories(
            double tdee,
            string goal)
        {
            double target = goal switch
            {
                "Giảm cân" => tdee - 500,
                "Tăng cân" => tdee + 400,
                _ => tdee
            };

            return (int)Math.Round(target);
        }

        // ==========================================
        // 5. REGISTER
        // ==========================================

        [AllowAnonymous]
        [EnableRateLimiting("login")]
        [HttpPost("register")]
        public async Task<IActionResult> Register(
            [FromBody] RegisterDto dto)
        {
            string email = NormalizeEmail(dto.Email);
            string fullName = (dto.FullName ?? "").Trim();

            if (fullName.Length < 2 || fullName.Length > 100)
            {
                return BadRequest(
                    "Họ tên phải có từ 2 đến 100 ký tự.");
            }

            if (!IsValidEmail(email))
            {
                return BadRequest("Email không hợp lệ.");
            }

            if (!IsValidPassword(dto.Password))
            {
                return BadRequest(
                    "Mật khẩu phải có ít nhất 8 ký tự " +
                    "và không vượt quá 72 byte UTF-8.");
            }

            if (dto.Age < 18 || dto.Age > 100)
            {
                return BadRequest(
                    "Hệ thống hiện hỗ trợ người từ 18 đến 100 tuổi.");
            }

            if (!double.IsFinite(dto.Height)
                || dto.Height < 100
                || dto.Height > 250)
            {
                return BadRequest(
                    "Chiều cao phải nằm trong khoảng 100 - 250 cm.");
            }

            if (!double.IsFinite(dto.Weight)
                || dto.Weight < 25
                || dto.Weight > 350)
            {
                return BadRequest(
                    "Cân nặng phải nằm trong khoảng 25 - 350 kg.");
            }

            if (dto.Gender != "Nam" && dto.Gender != "Nữ")
            {
                return BadRequest("Giới tính không hợp lệ.");
            }

            if (!IsValidActivity(dto.ActivityLevel))
            {
                return BadRequest(
                    "Mức độ vận động không hợp lệ.");
            }

            if (!IsValidGoal(dto.Goal))
            {
                return BadRequest("Mục tiêu không hợp lệ.");
            }

            bool exists = await _context.Users.AnyAsync(
                u => u.Email.ToLower() == email);

            if (exists)
            {
                return BadRequest(
                    "Email này đã được đăng ký tài khoản.");
            }

            double bmr = CalculateBmr(
                dto.Gender,
                dto.Age,
                dto.Height,
                dto.Weight);

            double tdee =
                bmr * GetActivityFactor(dto.ActivityLevel);

            int targetCalories =
                CalculateTargetCalories(tdee, dto.Goal);

            double heightM = dto.Height / 100.0;
            double bmi = dto.Weight / (heightM * heightM);

            // Không tự động tạo mục tiêu giảm cân
            // cho người có BMI thấp.
            if (dto.Goal == "Giảm cân" && bmi < 18.5)
            {
                return BadRequest(
                    "Mục tiêu giảm cân không phù hợp với " +
                    "chỉ số BMI hiện tại.");
            }

            if (targetCalories < 1200)
            {
                return BadRequest(
                    "Không thể tự động thiết lập mục tiêu năng lượng " +
                    "an toàn từ thông tin hiện tại. " +
                    "Vui lòng tham khảo chuyên gia dinh dưỡng.");
            }

            double targetWater =
                Math.Round(dto.Weight * 0.035, 1);

            var user = new User
            {
                FullName = fullName,
                Email = email,

                PasswordHash =
                    BCrypt.Net.BCrypt.HashPassword(dto.Password),

                Gender = dto.Gender,
                Age = dto.Age,
                Height = dto.Height,
                Weight = dto.Weight,
                ActivityLevel = dto.ActivityLevel,
                Goal = dto.Goal,
                TargetCalories = targetCalories,
                TargetWater = targetWater,

                // Giữ tương thích dữ liệu Role hiện tại.
                RoleId = 1
            };

            _context.Users.Add(user);

            try
            {
                await _context.SaveChangesAsync();
            }
            catch (DbUpdateException ex)
            {
                _logger.LogError(
                    ex,
                    "Không thể lưu tài khoản mới.");

                return StatusCode(
                    500,
                    "Không thể đăng ký tài khoản lúc này.");
            }

            return Ok(new
            {
                message = "Đăng ký tài khoản thành công!",
                bmrEstimated = Math.Round(bmr, 1),
                tdeeEstimated = Math.Round(tdee, 1),
                targetCalories
            });
        }

        // ==========================================
        // 6. LOGIN
        // ==========================================

        [AllowAnonymous]
        [EnableRateLimiting("login")]
        [HttpPost("login")]
        public async Task<IActionResult> Login(
            [FromBody] LoginDto dto)
        {
            string email = NormalizeEmail(dto.Email);

            if (!IsValidEmail(email)
                || string.IsNullOrWhiteSpace(dto.Password)
                || Encoding.UTF8.GetByteCount(dto.Password) > 72)
            {
                return Unauthorized(new
                {
                    message = "Email hoặc mật khẩu không chính xác!"
                });
            }

            var user = await _context.Users
                .Include(u => u.Role)
                .FirstOrDefaultAsync(
                    u => u.Email.ToLower() == email);

            if (user == null
                || !BCrypt.Net.BCrypt.Verify(
                    dto.Password,
                    user.PasswordHash))
            {
                return Unauthorized(new
                {
                    message = "Email hoặc mật khẩu không chính xác!"
                });
            }

            string roleName =
                user.Role?.RoleName ?? "User";

            string jwtKey = _config["Jwt:Key"]
                ?? throw new InvalidOperationException(
                    "Chưa cấu hình khóa JWT.");

            string issuer = _config["Jwt:Issuer"]
                ?? throw new InvalidOperationException(
                    "Chưa cấu hình JWT Issuer.");

            string audience = _config["Jwt:Audience"]
                ?? throw new InvalidOperationException(
                    "Chưa cấu hình JWT Audience.");

            byte[] key = Encoding.UTF8.GetBytes(jwtKey);

            var claims = new List<Claim>
            {
                new Claim(
                    ClaimTypes.NameIdentifier,
                    user.UserId.ToString()),

                new Claim(
                    ClaimTypes.Email,
                    user.Email ?? string.Empty),

                new Claim(
                    ClaimTypes.Name,
                    user.FullName ?? string.Empty),

                new Claim(
                    ClaimTypes.Role,
                    roleName),

                new Claim(
                    JwtRegisteredClaimNames.Jti,
                    Guid.NewGuid().ToString())
            };

            var expiresAt = DateTime.UtcNow.AddHours(24);

            var tokenDescriptor = new SecurityTokenDescriptor
            {
                Subject = new ClaimsIdentity(claims),

                IssuedAt = DateTime.UtcNow,
                Expires = expiresAt,

                Issuer = issuer,
                Audience = audience,

                SigningCredentials = new SigningCredentials(
                    new SymmetricSecurityKey(key),
                    SecurityAlgorithms.HmacSha256)
            };

            var tokenHandler =
                new JwtSecurityTokenHandler();

            var token =
                tokenHandler.CreateToken(tokenDescriptor);

            string jwtString =
                tokenHandler.WriteToken(token);

            return Ok(new
            {
                token = jwtString,
                role = roleName,
                expiresAt,

                user = new
                {
                    user.UserId,
                    user.FullName,
                    user.Email,
                    role = roleName
                }
            });
        }

        // ==========================================
        // 7. OTP SECURITY HELPERS
        // ==========================================

        private static string GetOtpKey(string email)
        {
            return $"auth:otp:{email}";
        }

        private static string GetCooldownKey(string email)
        {
            return $"auth:cooldown:{email}";
        }

        private byte[] HashOtp(string email, string otp)
        {
            string secret = _config["Jwt:Key"]
                ?? throw new InvalidOperationException(
                    "Chưa cấu hình khóa bảo mật.");

            byte[] key = Encoding.UTF8.GetBytes(secret);

            byte[] data = Encoding.UTF8.GetBytes(
                $"password-reset:{email}:{otp}");

            return HMACSHA256.HashData(key, data);
        }

        private IActionResult GenericOtpResponse()
        {
            return Ok(new
            {
                message =
                    "Nếu email đã được đăng ký, mã OTP sẽ được gửi. " +
                    "Vui lòng kiểm tra hộp thư đến hoặc thư rác."
            });
        }

        // ==========================================
        // 8. FORGOT PASSWORD
        // ==========================================

        [AllowAnonymous]
        [EnableRateLimiting("otp")]
        [HttpPost("forgot-password")]
        public async Task<IActionResult> ForgotPassword(
            [FromBody] ForgotPasswordDto dto)
        {
            string email = NormalizeEmail(dto.Email);

            if (!IsValidEmail(email))
            {
                return BadRequest("Email không hợp lệ.");
            }

            string cooldownKey = GetCooldownKey(email);

            lock (OtpLock)
            {
                if (_cache.TryGetValue(cooldownKey, out _))
                {
                    return GenericOtpResponse();
                }

                _cache.Set(
                    cooldownKey,
                    true,
                    TimeSpan.FromSeconds(OtpCooldownSeconds));
            }

            var user = await _context.Users
                .AsNoTracking()
                .FirstOrDefaultAsync(
                    u => u.Email.ToLower() == email);

            if (user == null)
            {
                return GenericOtpResponse();
            }

            string otp = RandomNumberGenerator
                .GetInt32(100000, 1000000)
                .ToString();

            string otpKey = GetOtpKey(email);

            var otpRecord = new OtpRecord
            {
                Hash = HashOtp(email, otp),

                ExpireAt = DateTime.UtcNow
                    .AddMinutes(OtpExpiryMinutes),

                FailedAttempts = 0
            };

            lock (OtpLock)
            {
                _cache.Set(
                    otpKey,
                    otpRecord,
                    TimeSpan.FromMinutes(OtpExpiryMinutes));
            }

            try
            {
                await SendOtpEmailAsync(
                    user.Email,
                    user.FullName,
                    otp);
            }
            catch (Exception ex)
            {
                lock (OtpLock)
                {
                    if (_cache.TryGetValue<OtpRecord>(
                        otpKey,
                        out var current)
                        && ReferenceEquals(current, otpRecord))
                    {
                        _cache.Remove(otpKey);
                    }
                }

                _logger.LogError(
                    ex,
                    "Không thể gửi email khôi phục mật khẩu.");
            }

            return GenericOtpResponse();
        }

        // ==========================================
        // 9. SEND OTP EMAIL
        // ==========================================

        private async Task SendOtpEmailAsync(
            string email,
            string fullName,
            string otp)
        {
            string smtpServer =
                _config["EmailSettings:SmtpServer"]
                ?? "smtp.gmail.com";

            int port = _config.GetValue<int>(
                "EmailSettings:Port", 587);

            string senderEmail =
                _config["EmailSettings:SenderEmail"]
                ?? throw new InvalidOperationException(
                    "Chưa cấu hình email gửi.");

            string senderPassword =
                _config["EmailSettings:SenderPassword"]
                ?? throw new InvalidOperationException(
                    "Chưa cấu hình mật khẩu email.");

            string senderName =
                _config["EmailSettings:SenderName"]
                ?? "LifeSmart Security";

            string safeName =
                WebUtility.HtmlEncode(fullName);

            using var mailMessage = new MailMessage
            {
                From = new MailAddress(
                    senderEmail,
                    senderName),

                Subject = "[LifeSmart] Khôi phục mật khẩu",

                IsBodyHtml = true,

                Body = $@"
                    <div style='font-family:Arial,sans-serif;
                                max-width:520px;
                                margin:auto;
                                padding:24px;
                                border:1px solid #e2e8f0;
                                border-radius:12px;'>

                        <h2 style='color:#059669;'>
                            LifeSmart Security
                        </h2>

                        <p>Xin chào <strong>{safeName}</strong>,</p>

                        <p>
                            Bạn vừa yêu cầu đặt lại mật khẩu
                            cho tài khoản LifeSmart.
                        </p>

                        <div style='text-align:center;
                                    padding:24px;
                                    background:#ecfdf5;
                                    border-radius:8px;'>

                            <strong style='font-size:32px;
                                           letter-spacing:6px;
                                           color:#059669;'>
                                {otp}
                            </strong>

                        </div>

                        <p>
                            Mã OTP có hiệu lực trong
                            {OtpExpiryMinutes} phút.
                        </p>

                        <p>
                            Không chia sẻ mã này với bất kỳ ai.
                        </p>

                        <p>
                            Nếu bạn không yêu cầu đặt lại mật khẩu,
                            hãy bỏ qua email này.
                        </p>

                        <hr />

                        <small style='color:#64748b;'>
                            LifeSmart - Trợ lý lối sống cá nhân.
                        </small>

                    </div>"
            };

            mailMessage.To.Add(new MailAddress(email));

            using var smtpClient =
                new SmtpClient(smtpServer, port)
                {
                    Credentials = new NetworkCredential(
                        senderEmail,
                        senderPassword),

                    EnableSsl = true,
                    Timeout = 15000
                };

            using var cancellation =
                new CancellationTokenSource(
                    TimeSpan.FromSeconds(15));

            await smtpClient.SendMailAsync(
                mailMessage,
                cancellation.Token);
        }

        // ==========================================
        // 10. RESET PASSWORD
        // ==========================================

        [AllowAnonymous]
        [EnableRateLimiting("otp")]
        [HttpPost("reset-password")]
        public async Task<IActionResult> ResetPassword(
            [FromBody] ResetPasswordDto dto)
        {
            string email = NormalizeEmail(dto.Email);
            string otp = (dto.Otp ?? "").Trim();

            if (!IsValidEmail(email))
            {
                return BadRequest("Email không hợp lệ.");
            }

            if (otp.Length != 6
                || !otp.All(c => c >= '0' && c <= '9'))
            {
                return BadRequest(
                    "Mã OTP phải gồm 6 chữ số.");
            }

            if (!IsValidPassword(dto.NewPassword))
            {
                return BadRequest(
                    "Mật khẩu mới phải có ít nhất 8 ký tự " +
                    "và không vượt quá 72 byte UTF-8.");
            }

            string otpKey = GetOtpKey(email);

            byte[] submittedHash = HashOtp(email, otp);

            lock (OtpLock)
            {
                if (!_cache.TryGetValue<OtpRecord>(
                    otpKey,
                    out var record)
                    || record == null)
                {
                    return BadRequest(
                        "Mã OTP không hợp lệ hoặc đã hết hạn.");
                }

                if (record.ExpireAt <= DateTime.UtcNow
                    || record.FailedAttempts >= MaxOtpAttempts)
                {
                    _cache.Remove(otpKey);

                    return BadRequest(
                        "Mã OTP không hợp lệ hoặc đã hết hạn.");
                }

                bool isCorrect =
                    CryptographicOperations.FixedTimeEquals(
                        record.Hash,
                        submittedHash);

                if (!isCorrect)
                {
                    record.FailedAttempts++;

                    if (record.FailedAttempts >= MaxOtpAttempts)
                    {
                        _cache.Remove(otpKey);

                        return BadRequest(
                            "Bạn đã nhập sai OTP quá nhiều lần. " +
                            "Vui lòng yêu cầu mã mới.");
                    }

                    return BadRequest(
                        "Mã xác nhận OTP không đúng.");
                }

                // OTP chỉ được sử dụng một lần.
                _cache.Remove(otpKey);
            }

            var user = await _context.Users
                .FirstOrDefaultAsync(
                    u => u.Email.ToLower() == email);

            if (user == null)
            {
                return BadRequest(
                    "Không thể đặt lại mật khẩu.");
            }

            user.PasswordHash =
                BCrypt.Net.BCrypt.HashPassword(
                    dto.NewPassword);

            await _context.SaveChangesAsync();

            return Ok(new
            {
                message =
                    "Đổi mật khẩu thành công! " +
                    "Bạn có thể đăng nhập bằng mật khẩu mới."
            });
        }

        // ==========================================
        // 11. GET USER PROFILE
        // ==========================================

        [Authorize]
        [HttpGet("profile")]
        public async Task<IActionResult> GetProfile()
        {
            string? userIdClaim = User.FindFirst(
                ClaimTypes.NameIdentifier)?.Value;

            if (!int.TryParse(
                userIdClaim,
                out int userId)
                || userId <= 0)
            {
                return Unauthorized();
            }

            var user = await _context.Users
                .AsNoTracking()
                .Include(u => u.Role)
                .FirstOrDefaultAsync(
                    u => u.UserId == userId);

            if (user == null)
            {
                return NotFound(
                    "Người dùng không tồn tại.");
            }

            double heightM = user.Height / 100.0;

            double bmi = heightM > 0
                ? Math.Round(
                    user.Weight / (heightM * heightM), 2)
                : 0;

            string bmiCategory = bmi switch
            {
                <= 0 => "Chưa đủ dữ liệu",
                < 18.5 => "Thiếu cân",
                < 25 => "Bình thường",
                < 30 => "Thừa cân",
                _ => "Béo phì"
            };

            double bmr = CalculateBmr(
                user.Gender,
                user.Age,
                user.Height,
                user.Weight);

            double tdee =
                bmr * GetActivityFactor(
                    user.ActivityLevel);

            return Ok(new
            {
                user.UserId,
                user.FullName,
                user.Email,

                role = user.Role?.RoleName ?? "User",

                user.Gender,
                user.Age,
                user.Height,
                user.Weight,
                user.ActivityLevel,
                user.Goal,
                user.TargetWater,
                user.TargetCalories,

                bmi,
                bmiCategory,

                bmr = Math.Round(bmr, 1),
                tdee = Math.Round(tdee, 1),

                naturalBurnDesc =
                    $"Năng lượng chuyển hóa cơ bản " +
                    $"ước tính khoảng {Math.Round(bmr):N0} " +
                    "kcal/ngày khi nghỉ ngơi."
            });
        }
    }
}