# Tab mở rộng: Dịch vụ đi kèm, Thanh toán, Lịch sử trạng thái và Bảo trì phòng
from datetime import date, timedelta
import streamlit as st
from frontend.api_client import api_get, api_post, done


def show_extensions_tab(vai_tro, today: date):
    st.subheader("🧩 Dịch vụ đi kèm, Thanh toán & Lịch sử trạng thái")

    dat_phong_id = st.number_input("Mã đơn đặt phòng (dat_phong_id)", min_value=1, value=1, step=1, key="ext_dp_id")

    data = api_get(f"/api/dat-phong/{int(dat_phong_id)}/chi-tiet")
    if isinstance(data, dict) and data.get("error"):
        st.warning(data["error"])
    elif isinstance(data, dict):
        t1, t2 = st.columns(2)
        with t1:
            st.markdown("**Dịch vụ đã gắn (`chi_tiet_dich_vu`)**")
            ds_dv = data.get("dich_vu", [])
            if ds_dv:
                st.dataframe(ds_dv, width="stretch", hide_index=True)
            else:
                st.caption("Chưa có dịch vụ nào.")
        with t2:
            st.markdown("**Thanh toán (`thanh_toan`)**")
            ds_tt = data.get("thanh_toan", [])
            if ds_tt:
                st.dataframe(ds_tt, width="stretch", hide_index=True)
            else:
                st.caption("Chưa có giao dịch thanh toán.")

        st.markdown("**Lịch sử trạng thái (`lich_su_trang_thai`)**")
        ds_ls = data.get("lich_su", [])
        if ds_ls:
            st.dataframe(ds_ls, width="stretch", hide_index=True)
        else:
            st.caption("Chưa có lịch sử trạng thái.")

    st.divider()
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("##### ➕ Thêm dịch vụ vào đơn")
        ds_dich_vu = api_get("/api/dich-vu")
        if isinstance(ds_dich_vu, list) and ds_dich_vu:
            dv_map = {f"{dv['ten']} ({dv['don_gia']:,.0f} đ)": dv for dv in ds_dich_vu}
            chon_dv = st.selectbox("Chọn dịch vụ", list(dv_map.keys()), key="ext_dv_pick")
            so_luong = st.number_input("Số lượng", min_value=1, value=1, step=1, key="ext_dv_qty")
            if st.button("Thêm dịch vụ vào đơn", key="btn_them_dv", type="primary"):
                dv_chon = dv_map[chon_dv]
                res = api_post(
                    f"/api/dat-phong/{int(dat_phong_id)}/dich-vu",
                    {"dich_vu_id": dv_chon["id"], "so_luong": int(so_luong)},
                )
                if res.get("error"):
                    st.error(res["error"])
                else:
                    done(
                        f"Đã thêm '{dv_chon['ten']}' vào đơn #{int(dat_phong_id)} — "
                        f"tổng số lượng: {res['so_luong']} (đơn giá: {res['don_gia']:,.0f} đ)"
                    )
        else:
            st.info("Chưa có dữ liệu bảng `dich_vu`.")

    with c2:
        st.markdown("##### 💳 Ghi nhận thanh toán")
        so_tien = st.number_input("Số tiền thanh toán (VNĐ)", min_value=1000.0, value=500000.0, step=50000.0, key="ext_tt_tien")
        phuong_thuc = st.selectbox("Phương thức", ["chuyen_khoan", "the", "tien_mat"], key="ext_tt_pt")
        if vai_tro in ("nhan_vien", "quan_tri"):
            lua_chon_tt = ["da_thanh_toan", "cho_xu_ly", "that_bai", "hoan_tien"]
        else:
            lua_chon_tt = ["cho_xu_ly"]
        trang_thai_tt = st.selectbox("Trạng thái", lua_chon_tt, key="ext_tt_st")

        if st.button("Ghi nhận thanh toán", key="btn_them_tt", type="primary"):
            res = api_post(
                f"/api/dat-phong/{int(dat_phong_id)}/thanh-toan",
                {"so_tien": float(so_tien), "phuong_thuc": phuong_thuc, "trang_thai": trang_thai_tt},
            )
            if res.get("error"):
                st.error(res["error"])
            else:
                thoi_gian = f", thời gian trả: {res['thoi_gian_tra']}" if res.get("thoi_gian_tra") else ""
                done(
                    f"Đã ghi nhận giao dịch #{res['id']} cho đơn #{int(dat_phong_id)} — "
                    f"{so_tien:,.0f} đ ({res['trang_thai']}{thoi_gian})"
                )

    st.divider()
    st.subheader("🛠️ Lịch bảo trì phòng (`bao_tri_phong`)")
    ds_bao_tri = api_get("/api/bao-tri")
    if isinstance(ds_bao_tri, list):
        st.dataframe(ds_bao_tri, width="stretch", hide_index=True)
    else:
        st.error(ds_bao_tri.get("error", "Không tải được danh sách lịch bảo trì."))

    if vai_tro in ("nhan_vien", "quan_tri"):
        with st.form("form_bao_tri"):
            st.write("**Tạo lịch bảo trì mới (trigger sẽ chặn nếu trùng đơn đặt phòng đang hoạt động)**")
            b1, b2, b3, b4 = st.columns([1, 1.5, 1.5, 2])
            phong_id = b1.number_input("ID Phòng", min_value=1, value=1, step=1)
            tu_ngay = b2.date_input("Từ ngày", value=today + timedelta(days=90), min_value=today)
            den_ngay = b3.date_input("Đến ngày", value=today + timedelta(days=92), min_value=today)
            ly_do = b4.text_input("Lý do", value="Bảo trì điều hòa")
            if st.form_submit_button("Tạo lịch bảo trì", type="primary"):
                res = api_post(
                    "/api/bao-tri",
                    {
                        "phong_id": int(phong_id),
                        "ngay_bat_dau": str(tu_ngay),
                        "ngay_ket_thuc": str(den_ngay),
                        "ly_do": ly_do,
                    },
                )
                if res.get("error"):
                    st.error(res["error"])
                else:
                    done(f"Đã tạo lịch bảo trì #{res['id']} cho phòng #{int(phong_id)} ({tu_ngay} → {den_ngay}).")
