using System.Text.Json;

namespace SmartLifePlanner.Services.AI
{
    public interface IAiModelClient
    {
        Task<JsonElement> RecommendAsync(
            object request,
            CancellationToken cancellationToken = default);
    }
}
