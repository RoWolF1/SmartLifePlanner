using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using SmartLifePlanner.Services.AI;
using System.Security.Claims;

namespace SmartLifePlanner.Controllers
{
    [ApiController]
    [Authorize]
    [Route("api/ai")]
    public class AiMiningController : ControllerBase
    {
        private readonly AiMiningService _service;

        public AiMiningController(
            AiMiningService service)
        {
            _service = service;
        }

        [HttpGet("mining-data")]
        public async Task<IActionResult> GetMiningData()
        {
            var claim = User.FindFirst(
                ClaimTypes.NameIdentifier)?.Value;

            if (!int.TryParse(claim, out int userId))
            {
                return Unauthorized();
            }

            var history =
                await _service.GetHistoryAsync(userId);

            return Ok(history);
        }

        [HttpPost("mine")]
        public async Task<IActionResult> Mine(
            CancellationToken cancellationToken)
        {
            var claim = User.FindFirst(
                ClaimTypes.NameIdentifier)?.Value;

            if (!int.TryParse(claim, out int userId))
            {
                return Unauthorized();
            }

            try
            {
                var result = await _service.AnalyzeAsync(
                    userId,
                    cancellationToken);

                var status = result
                    .GetProperty("upstream_status")
                    .GetInt32();

                var data = result.GetProperty("data");

                return StatusCode(status, data);
            }
            catch (HttpRequestException)
            {
                return StatusCode(503, new
                {
                    message =
                        "Python AI Service chua san sang"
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