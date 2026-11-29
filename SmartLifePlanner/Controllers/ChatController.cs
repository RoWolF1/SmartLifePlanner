using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using SmartLifePlanner.Models;
using System.Security.Claims;
using System.Net.Http.Json;
using System.Text.Json;

namespace SmartLifePlanner.Controllers
{
    [Authorize]
    [ApiController]
    [Route("api/[controller]")]
    public class ChatController : ControllerBase
    {
        private readonly LifeSmartDbContext _context;
        private readonly IHttpClientFactory _httpClientFactory;

        public ChatController(
            LifeSmartDbContext context,
            IHttpClientFactory httpClientFactory)
        {
            _context = context;
            _httpClientFactory = httpClientFactory;
        }

        public class ChatRequestDto
        {
            public int UserId { get; set; }
            public string Message { get; set; } = "";
        }

        [HttpGet("history")]
        public async Task<IActionResult> GetChatHistory()
        {
            if (!int.TryParse(
                User.FindFirstValue(ClaimTypes.NameIdentifier),
                out int userId))
                return Unauthorized();

            var history = await _context.ChatMessages
                .Where(c => c.UserId == userId)
                .OrderByDescending(c => c.CreatedAt)
                .Take(50)
                .OrderBy(c => c.CreatedAt)
                .Select(c => new
                {
                    c.MessageId,
                    c.Sender,
                    c.MessageText,
                    Time = c.CreatedAt.ToString("HH:mm")
                })
                .ToListAsync();

            return Ok(history);
        }

        [HttpPost("ask")]
        public async Task<IActionResult> AskAi(
            [FromBody] ChatRequestDto req)
        {
            if (!int.TryParse(
                User.FindFirstValue(ClaimTypes.NameIdentifier),
                out int userId))
                return Unauthorized();

            if (string.IsNullOrWhiteSpace(req.Message)
                || req.Message.Length > 2000)
                return BadRequest("Tin nhắn không hợp lệ.");

            var user = await _context.Users
                .FirstOrDefaultAsync(u => u.UserId == userId);

            if (user == null)
                return NotFound("Không tìm thấy người dùng.");

            var today = DateTime.Today;
            var yesterday = today.AddDays(-1);
            var tomorrow = today.AddDays(1);

            // 1. Tính chỉ số cơ thể

            double? bmi = null;
            double? bmr = null;
            double? tdee = null;

            if (user.Height > 0 && user.Weight > 0)
            {
                double heightM = user.Height / 100.0;

                bmi = Math.Round(
                    user.Weight / (heightM * heightM), 2);

                if (user.Age >= 18 &&
                    (user.Gender == "Nam" || user.Gender == "Nữ"))
                {
                    bmr = Math.Round(
                        10 * user.Weight
                        + 6.25 * user.Height
                        - 5 * user.Age
                        + (user.Gender == "Nam" ? 5 : -161), 2);
                }
            }

            double factor = user.ActivityLevel switch
            {
                "Ít vận động" => 1.2,
                "Vận động nhẹ" => 1.375,
                "Vận động vừa" => 1.55,
                "Vận động nhiều" => 1.725,
                "Rất nhiều" => 1.9,
                _ => 0
            };

            if (bmr.HasValue && factor > 0)
                tdee = Math.Round(bmr.Value * factor, 2);

            // 2. Món ăn thực tế hôm nay

            var eatenMeals = await _context.DailyMeals
                .Include(m => m.Meal)
                .Where(m => m.UserId == userId
                    && m.PlanDate >= today
                    && m.PlanDate < tomorrow
                    && m.IsEaten)
                .ToListAsync();

            // 3. Dữ liệu uống nước

            var waterLogs = await _context.WaterLogs
                .Where(w => w.UserId == userId
                    && w.LogDate >= yesterday
                    && w.LogDate < tomorrow)
                .ToListAsync();

            var waterToday = waterLogs
                .Where(w => w.LogDate.Date == today)
                .ToList();

            var waterYesterday = waterLogs
                .Where(w => w.LogDate.Date == yesterday)
                .ToList();

            int? waterTodayMl = waterToday.Count > 0
                ? waterToday.Sum(w => w.HydrationAmountMl)
                : null;

            int? waterYesterdayMl = waterYesterday.Count > 0
                ? waterYesterday.Sum(w => w.HydrationAmountMl)
                : null;

            // 4. Dữ liệu vận động

            var tracking = await _context.DailyTrackings
                .Where(t => t.UserId == userId
                    && t.TrackingDate >= today
                    && t.TrackingDate < tomorrow)
                .OrderByDescending(t => t.TrackingId)
                .FirstOrDefaultAsync();
            // Đồng bộ dữ liệu calo đã ghi nhận
            int? consumedCalories = tracking != null
                ? Convert.ToInt32(tracking.CaloriesConsumed)
                : eatenMeals.Count > 0
                    ? eatenMeals.Sum(m => m.Meal?.Calories ?? 0)
                    : null;

            // Tính lượng calo còn lại bằng backend
            int? remainingCalories =
                consumedCalories.HasValue && user.TargetCalories > 0
                    ? Math.Max(0,
                        user.TargetCalories - consumedCalories.Value)
                    : null;

            // 5. Dữ liệu giấc ngủ gần nhất

            var sleep = await _context.SleepLogs
                .Where(s => s.UserId == userId)
                .OrderByDescending(s => s.SleepDate)
                .ThenByDescending(s => s.SleepId)
                .FirstOrDefaultAsync();
            string sleepDurationText = sleep != null
                ? $"{sleep.DurationMinutes / 60} giờ {sleep.DurationMinutes % 60} phút"
                : "Chưa có dữ liệu";

            // 6. Đóng gói dữ liệu SQL Server

            string context = $"""
                Ngày hiện tại: {today:dd/MM/yyyy}

                HỒ SƠ NGƯỜI DÙNG:
                Tuổi: {user.Age}
                Giới tính: {user.Gender}
                Chiều cao: {user.Height} cm
                Cân nặng: {user.Weight} kg
                Mục tiêu: {user.Goal}
                Mức vận động: {user.ActivityLevel}
                BMI: {bmi?.ToString() ?? "Chưa có dữ liệu"}
                BMR kcal/ngày: {bmr?.ToString() ?? "Chưa có dữ liệu"}
                TDEE kcal/ngày: {tdee?.ToString() ?? "Chưa có dữ liệu"}

                DINH DƯỠNG:
                Mục tiêu calo: {user.TargetCalories} kcal
                Calo đã ăn hôm nay: {consumedCalories?.ToString() ?? "Chưa có dữ liệu"}
                Calo còn lại: {remainingCalories?.ToString() ?? "Chưa có dữ liệu"}

                UỐNG NƯỚC:
                Mục tiêu: {user.TargetWater} lít
                Nước hôm nay (ml): {waterTodayMl?.ToString() ?? "Chưa có dữ liệu"}
                Nước hôm qua (ml): {waterYesterdayMl?.ToString() ?? "Chưa có dữ liệu"}

                VẬN ĐỘNG:
                Số bước hôm nay: {tracking?.StepsCount.ToString() ?? "Chưa có dữ liệu"}

                GIẤC NGỦ GẦN NHẤT:
                Ngày ghi nhận: {sleep?.SleepDate.ToString("dd/MM/yyyy") ?? "Chưa có dữ liệu"}
                Giờ đi ngủ: {sleep?.BedTime.ToString("dd/MM/yyyy HH:mm") ?? "Chưa có dữ liệu"}
                Giờ thức dậy: {sleep?.WakeTime.ToString("dd/MM/yyyy HH:mm") ?? "Chưa có dữ liệu"}
                Thời lượng ngủ: {sleepDurationText}
                Tổng số phút ngủ: {sleep?.DurationMinutes.ToString() ?? "Chưa có dữ liệu"}
                Số chu kỳ ngủ: {sleep?.SleepCycles.ToString() ?? "Chưa có dữ liệu"}
                Chất lượng giấc ngủ: {sleep?.QualityRating ?? "Chưa có dữ liệu"}
                Điểm giấc ngủ: {sleep?.SleepScore.ToString() ?? "Chưa có dữ liệu"}/100

                Sử dụng thời lượng ngủ đã tính sẵn.
                Không yêu cầu bổ sung dữ liệu nếu bản ghi đã có đầy đủ.

                Chỉ sử dụng số liệu đã cung cấp.
                Không tự suy đoán dữ liệu còn thiếu.
                Không chẩn đoán bệnh hoặc kê thuốc.
                """;

            // 7. Gọi AI tự sinh v0.2

            try
            {
                var client = _httpClientFactory.CreateClient();
                client.Timeout = TimeSpan.FromSeconds(90);

                var response = await client.PostAsJsonAsync(
                    "http://127.0.0.1:8001/ai/generate",
                    new
                    {
                        message = req.Message,
                        context = context
                    });

                if (!response.IsSuccessStatusCode)
                {
                    return StatusCode(502, new
                    {
                        reply = "AI Server đang gặp lỗi."
                    });
                }

                var result = await response.Content
                    .ReadFromJsonAsync<JsonElement>();

                string reply = result
                    .GetProperty("reply")
                    .GetString() ?? "";

                if (string.IsNullOrWhiteSpace(reply))
                    return StatusCode(502, new
                    {
                        reply = "AI không trả về nội dung."
                    });

                // 8. Lưu lịch sử chat vào SQL Server

                _context.ChatMessages.AddRange(
                    new ChatMessage
                    {
                        UserId = userId,
                        Sender = "User",
                        MessageText = req.Message,
                        CreatedAt = DateTime.Now
                    },
                    new ChatMessage
                    {
                        UserId = userId,
                        Sender = "AI",
                        MessageText = reply,
                        CreatedAt = DateTime.Now
                    });

                await _context.SaveChangesAsync();

                return Ok(new
                {
                    reply = reply,
                    time = DateTime.Now.ToString("HH:mm"),
                    model_version = "slp-generative-v0.2"
                });
            }
            catch (HttpRequestException)
            {
                return StatusCode(503, new
                {
                    reply = "Chưa kết nối được AI Server port 8001."
                });
            }
            catch (TaskCanceledException)
            {
                return StatusCode(504, new
                {
                    reply = "AI phản hồi quá thời gian."
                });
            }
        }
    }
}