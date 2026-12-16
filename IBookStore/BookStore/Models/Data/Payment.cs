using System.ComponentModel.DataAnnotations;
using System.ComponentModel.DataAnnotations.Schema;

namespace BookStore.Models.Data
{
    public class Payment : BaseData
    {
        public int OrderId { get; set; }

        [Column(TypeName = "decimal(12,2)")]
        public decimal Amount { get; set; }

        [Required]
        [MaxLength(40)]
        public string PaymentMethod { get; set; } = "MOCK_BANKING";

        [Required]
        [MaxLength(30)]
        public string PaymentStatus { get; set; } = "SUCCESS";

        [Required]
        [MaxLength(100)]
        public string TransactionCode { get; set; } = string.Empty;
    }
}
