using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using SmartLifePlanner.Models;
using System.Security.Claims;
using System.ComponentModel.DataAnnotations;

namespace SmartLifePlanner.Controllers
{
    [ApiController]
    [Authorize]
    [Route("api/weight")]
    public class WeightController : ControllerBase
    {
        private readonly LifeSmartDbContext _context;

        public WeightController(LifeSmartDbContext context)
        {
            _context = context;
        }

        public class WeightRequest
        {
            [Range(20, 350)]
            public double WeightKg { get; set; }

            public DateTime? LogDate { get; set; }
        }

        [HttpPost("log")]
        public async Task<IActionResult> SaveWeight(
            [FromBody] WeightRequest request)
        {
            var claim = User.FindFirst(
                ClaimTypes.NameIdentifier)?.Value;

            if (!int.TryParse(claim, out int userId))
                return Unauthorized();

            var user = await _context.Users
                .FindAsync(userId);

            if (user == null)
                return NotFound();

            var date = request.LogDate?.Date
                ?? DateTime.Today;

            if (date > DateTime.Today)
                return BadRequest(
                    "Khong the ghi can nang tuong lai.");

            var existing = await _context.WeightLogs
                .FirstOrDefaultAsync(w =>
                    w.UserId == userId &&
                    w.LogDate == date);

            if (existing == null)
            {
                _context.WeightLogs.Add(new WeightLog
                {
                    UserId = userId,
                    WeightKg = request.WeightKg,
                    LogDate = date
                });
            }
            else
            {
                existing.WeightKg = request.WeightKg;
            }

            if (date == DateTime.Today)
            {
                user.Weight = request.WeightKg;
            }

            await _context.SaveChangesAsync();

            return Ok(new
            {
                message = "Luu can nang thanh cong",
                weightKg = request.WeightKg,
                logDate = date
            });
        }

        [HttpGet("history")]
        public async Task<IActionResult> GetHistory()
        {
            var claim = User.FindFirst(
                ClaimTypes.NameIdentifier)?.Value;

            if (!int.TryParse(claim, out int userId))
                return Unauthorized();

            var history = await _context.WeightLogs
                .AsNoTracking()
                .Where(w => w.UserId == userId)
                .OrderBy(w => w.LogDate)
                .Select(w => new
                {
                    date = w.LogDate,
                    weight_kg = w.WeightKg
                })
                .ToListAsync();

            return Ok(history);
        }
    }
}