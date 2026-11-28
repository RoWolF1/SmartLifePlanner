
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using SmartLifePlanner.Services.AI;
using System.Security.Claims;
using System.ComponentModel.DataAnnotations;

namespace SmartLifePlanner.Controllers
{
    [ApiController]
    [Authorize]
    [Route("api/ai")]
    public class AiRecommendationController : ControllerBase
    {
        private readonly AiDataService _dataService;
        private readonly IAiModelClient _aiClient;

        public AiRecommendationController(
            AiDataService dataService,
            IAiModelClient aiClient)
        {
            _dataService = dataService;
            _aiClient = aiClient;
        }

        public class RecommendationRequest
        {
            [Required]
            [StringLength(4000)]
            public string Message { get; set; } = "";

            public string MealType { get; set; } = "Dinner";

            public DateTime? TargetDate { get; set; }

            [Range(1, 10)]
            public int TopK { get; set; } = 3;
        }

        [HttpGet("meals")]
        public async Task<IActionResult> GetMeals()
        {
            return Ok(await _dataService.GetMealsAsync());
        }

        [HttpPost("recommend")]
        public async Task<IActionResult> Recommend(
            [FromBody] RecommendationRequest request,
            CancellationToken cancellationToken)
        {
            var claim = User.FindFirst(
                ClaimTypes.NameIdentifier)?.Value;

            if (!int.TryParse(claim, out int userId))
                return Unauthorized();

            var validTypes = new[]
            {
                "Breakfast",
                "Lunch",
                "Dinner"
            };

            if (!validTypes.Contains(request.MealType))
                return BadRequest("MealType không hợp lệ.");

            var date = request.TargetDate?.Date
                ?? DateTime.Today;

            if (date < DateTime.Today ||
                date > DateTime.Today.AddDays(1))
            {
                return BadRequest(
                    "Hiện chỉ hỗ trợ hôm nay và ngày mai.");
            }

            try
            {
                var payload =
                    await _dataService.BuildRequestAsync(
                        userId,
                        request.Message,
                        request.MealType,
                        date,
                        request.TopK);

                if (payload == null)
                    return NotFound("Không tìm thấy người dùng.");

                var result =
                    await _aiClient.RecommendAsync(
                        payload,
                        cancellationToken);

                return Ok(result);
            }
            catch (ArgumentException ex)
            {
                return BadRequest(ex.Message);
            }
            catch (HttpRequestException)
            {
                return StatusCode(503, new
                {
                    message = "AI Service chưa sẵn sàng."
                });
            }
            catch (TaskCanceledException)
                when (!cancellationToken.IsCancellationRequested)
            {
                return StatusCode(504, new
                {
                    message = "AI Service phản hồi quá chậm."
                });
            }
        }
    }
}
