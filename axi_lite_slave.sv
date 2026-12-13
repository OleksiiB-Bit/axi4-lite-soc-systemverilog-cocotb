module axi_lite_slave(
	//Global
	input logic aclk,
	input logic arstn,
	//Write Address (AW-Channel)
	input logic [3:0] s_axi_awaddr,
	input logic s_axi_awvalid,
	output logic s_axi_awready,
	//Write Data (W-Channel)
	input logic [31:0] s_axi_wdata,
	input logic [3:0] s_axi_wstrb,
	input logic s_axi_wvalid,
	output logic s_axi_wready,
	//Write Response (B-Channel)
	output logic [1:0] s_axi_bresp,
	output logic s_axi_bvalid,
	input logic s_axi_bready,
	//Read Address (AR-Channel)
	input logic [3:0] s_axi_araddr,
	input logic s_axi_arvalid,
	output logic s_axi_arready,
	//Read Data (R-Channel)
	output logic [31:0] s_axi_rdata,
	output logic [1:0] s_axi_rresp,
	output logic s_axi_rvalid,
	input logic s_axi_rready
);

//Build-In Memory-Mapped Registers (4 x 32-bit)
logic [31:0] slv_regs [0:3];

//Internal Buffers & Flags for AXI4-Lite Handshake
logic [3:0] awaddr_reg;
logic aw_done;
logic [31:0] wdata_reg;
logic [3:0] wstrb_reg;
logic w_done;

always_ff @(posedge aclk or negedge arstn) begin
	if (!arstn) begin
		for (int i = 0; i < 4; i++) slv_regs [i] <= 32'd0;
		aw_done <= 0;
		w_done <= 0;
		s_axi_bvalid <= 0;
		s_axi_bresp <= '0;
		s_axi_rvalid <= 0;
		s_axi_rresp <= '0;
		s_axi_rdata <= '0;
		awaddr_reg <= '0;
		wdata_reg <= '0;
		wstrb_reg <= '0;
	end else begin
		// Write Address (AW) Channel Handshake
		if (s_axi_awvalid && s_axi_awready) begin
			awaddr_reg <= s_axi_awaddr;
			aw_done <= 1;
		end
		// Write Data (W) Channel Handshake
		if (s_axi_wvalid && s_axi_wready) begin
			wdata_reg <= s_axi_wdata;
			wstrb_reg <= s_axi_wstrb;
			w_done <= 1;
		end
		// Register Write Execution & Write Response (BVALID)
		if (aw_done && w_done && !s_axi_bvalid) begin
			if (wstrb_reg[0]) slv_regs[awaddr_reg[3:2]][7:0] <= wdata_reg[7:0];
			if (wstrb_reg[1]) slv_regs[awaddr_reg[3:2]][15:8]  <= wdata_reg[15:8];
			if (wstrb_reg[2]) slv_regs[awaddr_reg[3:2]][23:16] <= wdata_reg[23:16];
			if (wstrb_reg[3]) slv_regs[awaddr_reg[3:2]][31:24] <= wdata_reg[31:24];
			s_axi_bvalid <= 1;
			s_axi_bresp <= '0; // OKAY
			aw_done <= 0;
			w_done <= 0;
		end
		// Write Response (B) Channel Handshake
		if (s_axi_bvalid && s_axi_bready) begin
			s_axi_bvalid <= 0;
		end
		// Read Address (AR) Channel Handshake
		if (s_axi_arvalid && s_axi_arready) begin
			s_axi_rdata <= slv_regs[s_axi_araddr[3:2]];
			s_axi_rresp <= 2'b00;
			s_axi_rvalid <= 1;
		end
		// Read Data (R) Channel Handshake
		if (s_axi_rvalid && s_axi_rready) begin
			s_axi_rvalid <= 0;
		end
	end
end

// Combinational Handshake Ready Signals
always_comb begin
	s_axi_awready = (!aw_done && !s_axi_bvalid);
	s_axi_wready = (!w_done && !s_axi_bvalid);
	s_axi_arready = (!s_axi_rvalid);
end
endmodule
