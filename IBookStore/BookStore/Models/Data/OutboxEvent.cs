using System.ComponentModel.DataAnnotations;
using System.ComponentModel.DataAnnotations.Schema;

namespace BookStore.Models.Data
{
    public class OutboxEvent
    {
        [Key]
        [MaxLength(64)]
        public string EventId { get; set; } = Guid.NewGuid().ToString();

        [Required]
        [MaxLength(64)]
        public string AggregateType { get; set; } = "ORDER";

        [Required]
        [MaxLength(64)]
        public string AggregateId { get; set; } = string.Empty;

        [Required]
        [MaxLength(64)]
        public string EventType { get; set; } = "ORDER_COMPLETED";

        [Required]
        [Column(TypeName = "longtext")]
        public string Payload { get; set; } = "{}";

        [Required]
        [MaxLength(20)]
        public string Status { get; set; } = "PENDING";

        public int RetryCount { get; set; } = 0;

        public DateTime CreatedAt { get; set; } = DateTime.UtcNow;

        public DateTime? ProcessedAt { get; set; }
    }
}
