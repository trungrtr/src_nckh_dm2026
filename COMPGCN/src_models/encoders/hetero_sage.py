import torch
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.nn import HeteroConv, SAGEConv

class HeteroGraphSAGEEncoder(nn.Module):
    def __init__(self, in_channels_dict, hidden_dim, num_layers, edge_types):
        """
        Heterogeneous GraphSAGE encoder cho đồ thị dị thể Học phần-Kỹ năng.

        Dùng SAGEConv (PyTorch Geometric) riêng cho từng loại quan hệ, bọc
        trong HeteroConv để tổng hợp qua nhiều loại quan hệ. Đây LÀ đúng công
        thức GraphSAGE gốc (Hamilton et al., 2017) ở phần aggregation, nhưng
        KHÔNG dùng cơ chế neighbor sampling đặc trưng của GraphSAGE gốc —
        toàn bộ pipeline train full-batch trên toàn đồ thị (không sampling),
        phù hợp vì quy mô đồ thị nhỏ (~1100 cạnh target).

        Aggregator: SAGEConv được khởi tạo với tham số mặc định, không truyền
        ``aggr`` tường minh. Giá trị thực tế đang chạy là ``aggr='mean'``
        (mặc định của PyG SAGEConv), tức neighbor aggregation dùng phép lấy
        trung bình:

            h_v^(l+1) = W1·h_v^(l) + W2·mean({h_u^(l) : u ∈ N_r(v)})

        Ở tầng HeteroConv, khi một node nhận message từ nhiều loại quan hệ
        khác nhau, các kết quả SAGEConv riêng lẻ được tổng hợp bằng phép
        ``aggr='mean'`` (truyền tường minh trong ``HeteroConv(..., aggr='mean')``).

        Khác với R-GCN: SAGEConv tách riêng self-transform (W1·h_v) và
        neighbor-transform (W2·mean(h_u)), không dùng chuẩn hóa 1/|N_r(v)|
        kiểu R-GCN. Mỗi loại quan hệ có cặp (W1, W2) riêng biệt, tổng cộng
        2 × num_edge_types × num_layers ma trận trọng số.

        KHÔNG sử dụng composition operator hay relation embedding — khác biệt
        cốt lõi so với CompGCN. Thông tin phân biệt quan hệ được mã hóa hoàn
        toàn qua các ma trận trọng số riêng (relation-specific weight matrices).

        Args:
            in_channels_dict (dict): Ánh xạ node_type → số chiều đặc trưng đầu vào.
            hidden_dim (int): Số chiều ẩn chung cho tất cả node sau projection.
            num_layers (int): Số lớp GNN (graph convolution layers).
            edge_types (list of tuple): Danh sách tất cả loại cạnh trong đồ thị dị thể,
                bao gồm cả cạnh nghịch đảo (rev_*) từ T.ToUndirected().
        """
        super().__init__()
        
        # 1. Input Projection Layer: Projects all node types to the same hidden_dim
        self.lin_dict = nn.ModuleDict()
        for node_type, in_channels in in_channels_dict.items():
            self.lin_dict[node_type] = nn.Linear(in_channels, hidden_dim)
            
        # 2. Graph Convolution Layers
        self.convs = nn.ModuleList()
        for _ in range(num_layers):
            conv_dict = {}
            for edge_type in edge_types:
                # SAGEConv(hidden_dim, hidden_dim) — dùng mặc định aggr='mean'
                conv_dict[edge_type] = SAGEConv(hidden_dim, hidden_dim)
            
            # HeteroConv tổng hợp kết quả từ nhiều loại quan hệ nhắm cùng một node
            # bằng phép mean aggregation (aggr='mean')
            self.convs.append(HeteroConv(conv_dict, aggr='mean'))
            
        # 3. Regularization
        self.dropout = nn.Dropout(p=0.3)

    def forward(self, x_dict, edge_index_dict):
        """
        Forward pass: projection → L lớp SAGEConv dị thể → node embeddings.

        Luồng xử lý:
            1. Chiếu (project) đặc trưng mỗi loại node về hidden_dim qua Linear + ReLU + Dropout.
            2. Qua L lớp HeteroConv (bọc SAGEConv riêng theo từng quan hệ):
               - Mỗi SAGEConv tính: W1·h_v + W2·mean(h_u) cho từng loại cạnh.
               - HeteroConv gộp kết quả từ nhiều loại cạnh bằng mean.
               - Áp dụng ReLU + Dropout sau mỗi lớp.
            3. Trả về embedding đã học cho mỗi loại node.

        Lưu ý: Không có relation embedding hay composition operator trong quá
        trình message passing. Relation embedding chỉ xuất hiện ở tầng decoder
        (DistMult) và được quản lý bởi model wrapper (CompGCNLinkPredictor).

        Args:
            x_dict (dict): {node_type: Tensor [num_nodes, in_features]} — đặc trưng đầu vào.
            edge_index_dict (dict): {(src, rel, dst): Tensor [2, num_edges]} — chỉ số cạnh.
            
        Returns:
            dict: {node_type: Tensor [num_nodes, hidden_dim]} — node embeddings đã học.
        """
        # Project inputs to hidden_dim
        h_dict = {}
        for node_type, x in x_dict.items():
            h_dict[node_type] = F.relu(self.lin_dict[node_type](x))
            h_dict[node_type] = self.dropout(h_dict[node_type])
            
        # Message Passing
        for conv in self.convs:
            h_dict = conv(h_dict, edge_index_dict)
            h_dict = {k: F.relu(v) for k, v in h_dict.items()}
            h_dict = {k: self.dropout(v) for k, v in h_dict.items()}
            
        return h_dict
