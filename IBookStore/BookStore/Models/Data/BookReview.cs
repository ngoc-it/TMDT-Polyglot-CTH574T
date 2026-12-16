using MongoDB.Bson.Serialization.Attributes;
using static BookStore.Constant.Enumerations;

namespace BookStore.Models.Data
{
    public class ReviewReply
    {
        public string Sender { get; set; } = "IBookStore Official";
        public string Comment { get; set; } = string.Empty;
        public DateTime RepliedAt { get; set; } = DateTime.UtcNow;
    }

    [BsonIgnoreExtraElements]
    public class BookReview : BaseData
    {
        public int BookId { get; set; }
        public int UserId { get; set; }
        public string UserName { get; set; } = string.Empty;
        public int Rating { get; set; }
        public string Comment { get; set; } = string.Empty;
        public ApproveStatus Status { get; set; } = ApproveStatus.Approve;
        public List<string> Images { get; set; } = new();
        public List<ReviewReply> Replies { get; set; } = new();
    }
}
