# Tab "Quản lý Đặt phòng" (dành cho nhan_vien và quan_tri)
import streamlit as st
from frontend.api_client import call_api, done
from frontend.queries import read_df


def show_manage_tab():
    st.subheader("📋 Danh sách toàn bộ đơn đặt phòng")
    df_all = read_df(
        """
        SELECT
            dp.id AS "Mã đơn",
            nd.ho_ten AS "Khách hàng",
            ks.ten AS "Khách sạn",
            p.so_phong AS "Số phòng",
            dp.khoang_thoi_gian::text AS "Khoảng ngày",
            dp.tong_tien AS "Tổng tiền",
            dp.trang_thai AS "Trạng thái"
        FROM dat_phong dp
        JOIN nguoi_dung nd ON dp.nguoi_dung_id = nd.id
        JOIN phong p ON dp.phong_id = p.id
        JOIN khach_san ks ON p.khach_san_id = ks.id
        ORDER BY dp.id DESC;
        """
    )
    st.dataframe(df_all, width="stretch", hide_index=True)

    with st.container(border=True):
        st.write("**Thao tác duyệt / hủy đơn (tự động giải phóng phòng khi chuyển sang `da_huy`)**")
        c1, c2, c3 = st.columns([1, 2, 1])
        dp_id = c1.number_input("Nhập Mã đơn", min_value=1, value=1, step=1)
        trang_thai_moi = c2.selectbox("Trạng thái mới", ["da_xac_nhan", "da_huy"])
        if c3.button("Lưu trạng thái", type="primary", width="stretch"):
            code, result = call_api(
                "PATCH",
                f"/api/dat-phong/{int(dp_id)}/trang-thai",
                json={"trang_thai": trang_thai_moi},
            )
            if code == 200:
                done(result["message"])
            else:
                st.error(result.get("error", "Cập nhật thất bại."))
