using Microsoft.EntityFrameworkCore;
using SmartLifePlanner.Models;
using System.Net.Http.Json;
using System.Text.Json;

namespace SmartLifePlanner.Services.AI
{
    public class AiPredictionService
    {
        private readonly LifeSmartDbContext _context;
        private readonly HttpClient _httpClient;

        public AiPredictionService(
            LifeSmartDbContext context,
            HttpClient httpClient)
        {
            _context = context;
            _httpClient = httpClient;
        }

        public async Task<object> GetHistoryAsync(
            int userId)
        {
            var end = DateTime.Today;
            var start = end.AddDays(-365);

            var weights = await _context.WeightLogs
                .AsNoTracking()
                .Where(w =>
                    w.UserId == userId &&
                    w.LogDate >= start &&
                    w.LogDate < end)
                .OrderBy(w => w.LogDate)
                .ToListAsync();

            var tracking = await _context.DailyTrackings
                .AsNoTracking()
                .Where(t =>
                    t.UserId == userId &&
                    t.TrackingDate >= start &&
                    t.TrackingDate < end)
                .ToListAsync();

            var sleep = await _context.SleepLogs
                .AsNoTracking()
                .Where(s =>
                    s.UserId == userId &&
                    s.SleepDate >= start &&
                    s.SleepDate < end)
                .ToListAsync();

            var activities = await _context.Activities
                .AsNoTracking()
                .Where(a =>
                    a.UserId == userId &&
                    a.LogDate >= start &&
                    a.LogDate < end)
                .ToListAsync();

            var records = weights.Select(w =>
            {
                var day = w.LogDate.Date;

                var daily = tracking
                    .Where(t => t.TrackingDate.Date == day)
                    .OrderByDescending(t => t.TrackingId)
                    .FirstOrDefault();

                var sleepLogs = sleep
                    .Where(s => s.SleepDate.Date == day)
                    .ToList();

                var activityLogs = activities
                    .Where(a => a.LogDate.Date == day)
                    .ToList();

                return new
                {
                    date = day.ToString("yyyy-MM-dd"),

                    weight_kg = w.WeightKg,

                    calories_consumed =
                        daily != null &&
                        daily.CaloriesConsumed > 0
                            ? (double?)daily.CaloriesConsumed
                            : null,

                    steps = daily?.StepsCount,

                    water_consumed = daily?.WaterConsumed,

                    sleep_hours = sleepLogs.Count > 0
                        ? (double?)sleepLogs.Sum(
                            s => s.DurationMinutes) / 60.0
                        : null,

                    calories_burned = activityLogs.Count > 0
                        ? (double?)activityLogs.Sum(
                            a => a.CaloriesBurned)
                        : null
                };
            }).ToList();

            return records;
        }

        public async Task<JsonElement> PredictAsync(
            int userId,
            CancellationToken cancellationToken)
        {
            var history = await GetHistoryAsync(userId);

            var payload = new
            {
                history,
                horizon_days = 7
            };

            using var response =
                await _httpClient.PostAsJsonAsync(
                    "ai/predict",
                    payload,
                    cancellationToken);

            if (!response.IsSuccessStatusCode)
            {
                return JsonSerializer.SerializeToElement(
                    new
                    {
                        status = "error",
                        upstream_status =
                            (int)response.StatusCode,
                        detail = await response.Content
                            .ReadAsStringAsync(
                                cancellationToken)
                    });
            }

            return await response.Content
                .ReadFromJsonAsync<JsonElement>(
                    cancellationToken: cancellationToken);
        }
    }
}