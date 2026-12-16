using System.Text.Json;
using AutoMapper;
using BookStore.Constant;
using BookStore.Models.Code;
using BookStore.Models.Data;
using BookStore.Models.Model;
using Microsoft.EntityFrameworkCore;
using X.PagedList;
using static BookStore.Constant.Enumerations;

namespace BookStore.Models.Service
{
    public class CartService : BaseService<Cart>, ICartService
    {
        private readonly IMapper _mapper;
        private readonly IBaseService<User> _userService;
        private readonly IBaseService<Book> _bookService;
        private readonly IBaseService<Order> _orderService;
        private readonly IBaseService<Voucher> _voucherService;
        private readonly IBaseService<Delivery> _deliveryService;
        private readonly IBaseService<OrderDetail> _orderDetailService;
        private readonly AppDbContext _dbContext;

        public CartService(IGenericRepository<Cart> baseRepo,
            ILogger<Cart> logger,
            IBaseService<User> userService,
            IBaseService<Book> bookService,
            IBaseService<Order> orderService,
            IBaseService<Voucher> voucherService,
            IBaseService<Delivery> deliveryService,
            IBaseService<OrderDetail> orderDetailService,
            AppDbContext dbContext,
            IMapper mapper) : base(baseRepo, logger)
        {
            _mapper = mapper;
            _userService = userService;
            _bookService = bookService;
            _orderService = orderService;
            _voucherService = voucherService;
            _deliveryService = deliveryService;
            _orderDetailService = orderDetailService;
            _dbContext = dbContext;
        }

        public async Task CancelOrder(int orderId, string reason)
        {
            var order = await _orderService.GetEntityById(orderId);

            if (order != null)
            {
                order.Status = OrderStatus.Cancel;
                order.CancelReason = reason;
                await _orderService.Update(order);

                // Update cộng lại số sách trong đơn vào số lượng
                var orderDetail = await _orderDetailService.GetList(x => x.OrderId == order.Id);

                foreach (var item in orderDetail)
                {
                    var book = await _bookService.GetEntityById(item.BookId);

                    if (book != null)
                    {
                        book.Quantity += item.Quantity;
                        await _bookService.Update(book);
                    }
                }
            }
        }

        public async Task CreateNewOrder(int userId, CartConfirmModel model)
        {
            // Giao dich ACID tren MySQL 8.0 + ExecutionStrategy + Khoa dong bi quan (SELECT ... FOR UPDATE) + Payments + Transactional Outbox
            var strategy = _dbContext.Database.CreateExecutionStrategy();
            await strategy.ExecuteAsync(async () =>
            {
                await using var transaction = await _dbContext.Database.BeginTransactionAsync();
                try
                {
                    var cartList = await _dbContext.Carts.Where(x => x.UserId == userId).ToListAsync();
                    if (!cartList.Any())
                    {
                        throw new InvalidOperationException("Gio hang trong, khong the tao don hang.");
                    }

                    var now = DateTime.Now;
                    var order = new Order()
                    {
                        UserId = userId,
                        VoucherId = model.VoucherId,
                        OrderCode = string.IsNullOrWhiteSpace(model.OrderCode) ? $"ORD_{Guid.NewGuid().ToString("N")[..10].ToUpper()}" : model.OrderCode,
                        PaymentType = model.PaymentType,
                        DeliveryId = model.DeliveryId,
                        CustomerName = model.CustomerName,
                        CustomerAddress = model.CustomerAddress,
                        PhoneNumber = model.PhoneNumber,
                        OrderNote = model.OrderNote,
                        Discount = model.Discount,
                        ShipCost = model.ShipCost,
                        TotalMoney = model.TotalMoney,
                        Status = Constant.Enumerations.OrderStatus.Waiting,
                        CancelReason = string.Empty,
                        CreatedDate = now,
                        UpdatedDate = now
                    };
                    _dbContext.Orders.Add(order);
                    await _dbContext.SaveChangesAsync();

                    var outboxItems = new List<object>();

                    // Khoa tung dong sach bang FOR UPDATE de chong ban am kho (Race Condition)
                    foreach (var c in cartList)
                    {
                        var book = await _dbContext.Books
                            .FromSqlInterpolated($"SELECT * FROM Books WHERE Id = {c.BookId} AND IsActive = 1 FOR UPDATE")
                            .FirstOrDefaultAsync();

                        if (book == null)
                        {
                            throw new InvalidOperationException($"Khong tim thay sach #{c.BookId}.");
                        }
                        if (book.Quantity < c.Quantity)
                        {
                            throw new InvalidOperationException($"Sach '{book.BookName}' chi con {book.Quantity} quyen trong kho.");
                        }

                        var unitPrice = (book.PriceDiscount != null && book.PriceDiscount != 0) ? (int)book.PriceDiscount : book.Price;
                        _dbContext.OrderDetails.Add(new OrderDetail
                        {
                            UserId = userId,
                            OrderId = order.Id,
                            BookId = c.BookId,
                            Quantity = c.Quantity,
                            BookImage = book.BookImage,
                            BookName = book.BookName,
                            PriceBuy = unitPrice * c.Quantity,
                            CreatedDate = now,
                            UpdatedDate = now
                        });

                        book.Quantity -= c.Quantity;
                        book.SoldQuantity += c.Quantity;
                        book.UpdatedDate = now;

                        outboxItems.Add(new
                        {
                            book_id = book.Id,
                            book_name = book.BookName,
                            quantity = c.Quantity
                        });
                    }

                    // Ghi giao dich thanh toan (Payments)
                    var txnCode = $"TXN_{Guid.NewGuid().ToString("N")[..12].ToUpper()}";
                    _dbContext.Payments.Add(new Payment
                    {
                        OrderId = order.Id,
                        Amount = order.TotalMoney,
                        PaymentMethod = order.PaymentType == PaymentType.Online ? "MOCK_BANKING" : "COD",
                        PaymentStatus = "SUCCESS",
                        TransactionCode = txnCode,
                        CreatedDate = now,
                        UpdatedDate = now
                    });

                    // Tru so luong neu co su dung voucher
                    if (model.VoucherId != null && model.VoucherId > 0)
                    {
                        var voucher = await _dbContext.Vouchers.FirstOrDefaultAsync(v => v.Id == model.VoucherId);
                        if (voucher != null)
                        {
                            voucher.UsedNumber += 1;
                            voucher.UpdatedDate = now;
                        }
                    }

                    // Ghi su kien Transactional Outbox de dong bo sang MongoDB book_catalog_view
                    _dbContext.OutboxEvents.Add(new OutboxEvent
                    {
                        EventId = Guid.NewGuid().ToString(),
                        AggregateType = "ORDER",
                        AggregateId = order.Id.ToString(),
                        EventType = "ORDER_COMPLETED",
                        Payload = JsonSerializer.Serialize(new
                        {
                            order_id = order.Id,
                            transaction_code = txnCode,
                            total_amount = order.TotalMoney,
                            items = outboxItems
                        }),
                        Status = "PENDING",
                        RetryCount = 0,
                        CreatedAt = DateTime.UtcNow
                    });

                    // Xoa gio hang
                    _dbContext.Carts.RemoveRange(cartList);

                    await _dbContext.SaveChangesAsync();
                    await transaction.CommitAsync();
                }
                catch
                {
                    await transaction.RollbackAsync();
                    throw;
                }
            });
        }

        public async Task<OrderViewModel> GetOrderDetail(int orderId)
        {
            var order = await _orderService.GetEntityById(orderId);
            var orderData = _mapper.Map<OrderViewModel>(order);

            var user = await _userService.GetEntityById(order.UserId);
            orderData.UserName = user.UserName;
            var delivery = await _deliveryService.GetEntityById(order.DeliveryId);
            orderData.DeliveryName = delivery.DeliveryName;

            orderData.OrderDetails = await _orderDetailService.GetList(x => x.OrderId == order.Id);

            return orderData;
        }

        public async Task<PagingModel<OrderViewModel>> GetPagingOrder(Enumerations.OrderStatus status, int? pageIndex, int? userId = null)
        {
            var orders = await _orderService.GetList(x => (userId == null ? x.Id > 0 : x.UserId == userId) && x.Status == status);
            var orderData = _mapper.Map<List<OrderViewModel>>(orders);

            foreach (var order in orderData)
            {
                var user = await _userService.GetEntityById(order.UserId);
                order.UserName = user.UserName;
                var delivery = await _deliveryService.GetEntityById(order.DeliveryId);
                order.DeliveryName = delivery.DeliveryName;

                order.OrderDetails = await _orderDetailService.GetList(x => x.OrderId == order.Id);
            }

            var pagingResult = new PagingModel<OrderViewModel>()
            {
                TotalRecord = orders.Count(),
                DataPaging = orderData.OrderByDescending(x => x.UpdatedDate).ToPagedList(pageIndex ?? 1, 10),
            };

            return pagingResult;
        }

        public async Task UpdateOrderStatus(int orderId, Enumerations.OrderStatus status)
        {
            var order = await _orderService.GetEntityById(orderId);

            if (order != null)
            {
                order.Status = status;
                await _orderService.Update(order);
            }
        }
    }
}
