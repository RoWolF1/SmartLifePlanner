
using System.Net.Http.Json;
using System.Text.Json;

namespace SmartLifePlanner.Services.AI
{
    public class AiModelClient : IAiModelClient
    {
        private readonly HttpClient _httpClient;

        public AiModelClient(HttpClient httpClient)
        {
            _httpClient = httpClient;
        }

        public async Task<JsonElement> RecommendAsync(
            object request,
            CancellationToken cancellationToken = default)
        {
            using var response =
                await _httpClient.PostAsJsonAsync(
                    "ai/recommend",
                    request,
                    cancellationToken);

            response.EnsureSuccessStatusCode();

            return await response.Content
                .ReadFromJsonAsync<JsonElement>(
                    cancellationToken: cancellationToken);
        }
    }
}
