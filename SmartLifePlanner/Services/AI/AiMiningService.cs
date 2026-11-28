using Microsoft.EntityFrameworkCore;
using SmartLifePlanner.Models;
using System.Net.Http.Json;
using System.Text.Json;

namespace SmartLifePlanner.Services.AI
{
    public class AiMiningService
    {
        private readonly LifeSmartDbContext _context;
        private readonly HttpClient _httpClient;

        public AiMiningService(
            LifeSmartDbContext context,
            HttpClient httpClient)
        {
            _context = context;
            _httpClient = httpClient;
        }

        public async Task<List<object>> GetHistoryAsync(
            int userId)
        {
            var end = DateTime.Today;
            var start = end.AddDays(-180);

            var tracking = await _context.DailyTrackings
                .AsNoTracking()
                .Where(x =>
                    x.UserId == userId &&
                    x.TrackingDate >= start &&
                    x.TrackingDate < end)
                .ToListAsync();

            var water = await _context.WaterLogs
                .AsNoTracking()
                .Where(x =>
                    x.UserId == userId &&
                    x.LogDate >= start &&
                    x.LogDate < end)
                .ToListAsync();

            var sleep = await _context.SleepLogs
                .AsNoTracking()
                .Where(x =>
                    x.UserId == userId &&
                    x.SleepDate >= start &&
                    x.SleepDate < end)
                .ToListAsync();

            var activities = await _context.Activities
                .AsNoTracking()
                .Where(x =>
                    x.UserId == userId &&
                    x.LogDate >= start &&
                    x.LogDate < end)
                .ToListAsync();

            var result = new List<object>();

            for (
                var day = start;
                day < end;
                day = day.AddDays(1))
            {
                var dailyTracking = tracking
                    .Where(x => x.TrackingDate.Date == day)
                    .OrderByDescending(x => x.TrackingId)
                    .FirstOrDefault();

                var dailyWater = water
                    .Where(x => x.LogDate.Date == day)
                    .ToList();

                var dailySleep = sleep
                    .Where(x => x.SleepDate.Date == day)
                    .ToList();

                var dailyActivities = activities
                    .Where(x => x.LogDate.Date == day)
                    .ToList();

                if (dailyTracking == null &&
                    dailyWater.Count == 0 &&
                    dailySleep.Count == 0 &&
                    dailyActivities.Count == 0)
                {
                    continue;
                }

                double? waterMl = dailyWater.Count > 0
                    ? dailyWater.Sum(x => x.HydrationAmountMl)
                    : null;

                double? sleepHours = dailySleep.Count > 0
                    ? dailySleep.Sum(x => x.DurationMinutes) / 60.0
                    : null;

                double? activityMinutes =
                    dailyActivities.Count > 0
                    ? dailyActivities.Sum(
                        x => x.DurationSeconds) / 60.0
                    : null;

                result.Add(new
                {
                    date = day.ToString("yyyy-MM-dd"),

                    calories_consumed =
                        dailyTracking?.CaloriesConsumed,

                    steps = dailyTracking?.StepsCount,

                    water_ml = waterMl,

                    sleep_hours = sleepHours,

                    activity_minutes = activityMinutes
                });
            }

            return result;
        }

        public async Task<JsonElement> AnalyzeAsync(
            int userId,
            CancellationToken cancellationToken = default)
        {
            var history = await GetHistoryAsync(userId);

            var request = new
            {
                history,
                demo_mode = false
            };

            using var response =
                await _httpClient.PostAsJsonAsync(
                    "ai/mine",
                    request,
                    cancellationToken);

            var data =
                await response.Content
                    .ReadFromJsonAsync<JsonElement>(
                        cancellationToken:
                            cancellationToken);

            return JsonSerializer.SerializeToElement(new
            {
                upstream_status = (int)response.StatusCode,
                data
            });
        }
    }
}