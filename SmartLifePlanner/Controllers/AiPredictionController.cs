using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using SmartLifePlanner.Services.AI;
using System.Security.Claims;

namespace SmartLifePlanner.Controllers
{
    [ApiController]
    [Authorize]
    [Route("api/ai")]
    public class AiPredictionController : ControllerBase
    {
        private readonly AiPredictionService _service;

        public AiPredictionController(
            AiPredictionService service)
        {
            _service = service;
        }

        [HttpGet("prediction-data")]
        public async Task<IActionResult> GetPredictionData()
        {
            var claim = User.FindFirst(
                ClaimTypes.NameIdentifier)?.Value;

            if (!int.TryParse(claim, out int userId))
                return Unauthorized();

            var history = await _service
                .GetHistoryAsync(userId);

            return Ok(history);
        }

        [HttpPost("predict")]
        public async Task<IActionResult> Predict(
            CancellationToken cancellationToken)
        {
            var claim = User.FindFirst(
                ClaimTypes.NameIdentifier)?.Value;

            if (!int.TryParse(claim, out int userId))
                return Unauthorized();

            try
            {
                var result = await _service.PredictAsync(
                    userId,
                    cancellationToken);

                if (result.TryGetProperty(
                    "upstream_status", out var status))
                {
                    return StatusCode(
                        status.GetInt32(),
                        result);
                }

                return Ok(result);
            }
            catch (HttpRequestException)
            {
                return StatusCode(503, new
                {
                    message = "Python AI Service chua san sang"
                });
            }
            catch (TaskCanceledException)
                when (!cancellationToken.IsCancellationRequested)
            {
                return StatusCode(504, new
                {
                    message = "AI Service timeout"
                });
            }
        }
    }
}