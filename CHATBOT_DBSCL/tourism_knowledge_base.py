# -*- coding: utf-8 -*-
"""
Cơ sở tri thức Du lịch Đồng bằng sông Cửu Long (ĐBSCL).
Phong cách diễn đạt tự nhiên, gần gũi như hướng dẫn viên bản địa miền Tây, không rập khuôn AI.
"""

from typing import Dict, Any, Optional, List

# Ánh xạ từ khóa nhận diện các điểm đến trong ĐBSCL
SPECIFIC_DESTINATIONS = {
    "Chợ nổi Cái Răng": ["chợ nổi cái răng", "cái răng", "chợ cái răng", "cai rang", "cho noi cai rang"],
    "Bến Ninh Kiều & Cầu đi bộ Tình Yêu": ["bến ninh kiều", "ninh kiều", "cầu tình yêu", "cầu đi bộ cần thơ", "cầu đi bộ ninh kiều", "du thuyền cần thơ", "ben ninh kieu", "ninh kieu", "cau tinh yeu"],
    "Cồn Sơn sinh thái": ["cồn sơn", "con son", "cá lóc bay", "ca loc bay", "bến đò cô bắc", "đò cô bắc", "bè cá bảy bon", "bảy bon", "làm bánh dân gian nam bộ"],
    "Nhà cổ Bình Thủy": ["nhà cổ bình thủy", "bình thủy", "binh thuy", "144 bùi hữu nghĩa", "nhà cổ họ dương", "nha co binh thuy"],
    "Khu bảo tồn thiên nhiên Lung Ngọc Hoàng": ["lung ngọc hoàng", "lung ngoc hoang", "kbt lung ngọc hoàng", "rừng tràm lung ngọc hoàng"],
    "Chợ nổi Ngã Bảy (Phụng Hiệp)": ["chợ nổi ngã bảy", "ngã bảy", "nga bay", "phụng hiệp", "phung hiep", "chợ nổi phụng hiệp", "cho noi nga bay"],
    "Khu văn hóa lịch sử Long Mỹ": ["long mỹ", "long my", "chương thiện", "chuong thien", "chiến thắng chương thiện", "di tích long mỹ", "di tich chuong thien"],
    "Chùa Dơi (Chùa Mahatup)": ["chùa dơi", "chua doi", "mahatup", "chùa mahatup", "dơi ngựa quạ"],
    "Chùa Chén Kiểu (Chùa Sà Lôn)": ["chùa chén kiểu", "chén kiểu", "chen kieu", "sà lôn", "sa lon", "chùa sà lôn", "wath sro loun", "chua chen kieu"],
    "Lễ hội Oóc Om Bóc & Đua ghe Ngo": ["oóc om bóc", "ooc om boc", "đua ghe ngo", "ghe ngo", "maspero", "maspéro", "lễ hội oóc om bóc", "cúng trăng", "dua ghe ngo", "lôi protip"],
    "Bánh pía Sóc Trăng & Bún nước lèo": ["bánh pía", "banh pia", "bún nước lèo", "bun nuoc leo", "bánh pía sóc trăng", "vũng thơm", "tân huê viên", "tân huê lợi"],
    "Rừng tràm Trà Sư": ["trà sư", "tra su", "rừng tràm trà sư", "cầu tre trà sư", "tịnh biên", "rung tram tra su"],
    "Miếu Bà Chúa Xứ Núi Sam & Cáp treo Núi Sam": ["bà chúa xứ", "ba chua xu", "núi sam", "nui sam", "cáp treo núi sam", "miếu bà chúa xứ", "châu đốc", "chau doc"],
    "Thành phố đảo Phú Quốc": ["phú quốc", "phu quoc", "hòn thơm", "hon thom", "cáp treo hòn thơm", "safari phú quốc", "đảo ngọc", "thành phố đảo phú quốc", "grand world phú quốc"],
    "Quần đảo Nam Du & Quần đảo Bà Lụa": ["nam du", "bà lụa", "ba lua", "quần đảo nam du", "quần đảo bà lụa", "kiên hải", "kiên lương"],
    "Thành phố Hà Tiên thập cảnh": ["hà tiên", "ha tien", "thạch động", "thach dong", "mũi nai", "mui nai", "hà tiên thập cảnh", "mạc cửu"],
    "Vùng Bảy Núi Thất Sơn & Hồ Tà Pạ": ["bảy núi", "bay nui", "thất sơn", "that son", "tà pạ", "ta pa", "hồ tà pạ", "gà đốt ô thum", "tri tôn", "tri ton"],
    "Khu du lịch Quốc gia Mũi Cà Mau & Cột mốc Tọa độ GPS 0001": ["mũi cà mau", "mui ca mau", "đất mũi", "dat mui", "gps 0001", "mốc tọa độ", "mốc 0001", "cực nam", "kdl mũi cà mau"],
    "Vườn quốc gia U Minh Hạ": ["u minh hạ", "u minh ha", "u minh", "gác kèo ong", "gac keo ong", "rừng u minh", "vqg u minh hạ"],
    "Cánh đồng Điện gió Bạc Liêu (Nhà máy điện gió ven biển)": ["điện gió", "dien gio", "quạt gió", "quat gio", "tuabin gió", "tua bin gio", "điện gió bạc liêu", "canh dong dien gio"],
    "Nhà Công tử Bạc Liêu & Quảng trường Hùng Vương": ["công tử bạc liêu", "cong tu bac lieu", "quảng trường hùng vương", "nhà công tử bạc liêu", "dinh thự công tử bạc liêu"],
    "Nhà thờ Tắc Sậy (Cha Diệp) & Mộ Cha Trương Bửu Diệp": ["tắc sậy", "tac say", "cha diệp", "cha diep", "trương bửu diệp", "nhà thờ cha diệp", "nhà thờ tắc sậy", "mộ cha diệp"],
    "Cua Cà Mau Năm Căn": ["cua cà mau", "cua ca mau", "cua năm căn", "cua nam can", "đặc sản cua", "mua cua", "cua biển cà mau", "cua cốm", "cua com", "cua hai da", "cua gạch", "cua thịt", "vựa cua", "vua cua"],
    "Làng hoa kiểng Sa Đéc": ["sa đéc", "sa dec", "làng hoa sa đéc", "làng hoa", "hoa kiểng sa đéc", "lang hoa sa dec"],
    "Vườn quốc gia Tràm Chim (Tam Nông)": ["tràm chim", "tram chim", "tam nông", "tam nong", "sếu đầu đỏ", "seu dau do", "vqg tràm chim"],
    "Khu di tích lịch sử Xẻo Quýt": ["xẻo quýt", "xeo quyt", "khu di tích xẻo quýt", "căn cứ xẻo quýt"],
    "Chợ nổi Cái Bè & Chùa Vĩnh Tràng": ["cái bè", "cai be", "vĩnh tràng", "vinh trang", "chợ nổi cái bè", "chùa vĩnh tràng", "tiền giang"],
    "Cù lao Thới Sơn (Cồn Lân)": ["thới sơn", "thoi son", "cồn lân", "con lan", "cù lao thới sơn"],
    "Trại rắn Đồng Tâm": ["đồng tâm", "dong tam", "trại rắn", "trai ran", "bảo tàng rắn", "trại rắn đồng tâm"],
    "Cù lao An Bình & Làng gốm Mang Thít": ["an bình", "an binh", "mang thít", "mang thit", "lò gốm", "vương quốc gốm đỏ", "cù lao an bình"],
    "Khu du lịch Cồn Phụng & Di tích Đạo Dừa": ["cồn phụng", "con phung", "đạo dừa", "dao dua", "ông đạo dừa", "kdl cồn phụng", "bến tre"],
    "Làng hoa cảnh Chợ Lách & Vườn cây ăn trái Cái Mơn": ["chợ lách", "cho lach", "cái mơn", "cai mon", "hoa cảnh chợ lách", "vườn cái mơn"],
    "Quần thể Ao Bà Om & Chùa Âng (Chùa Ângkorajaborey)": ["ao bà om", "ao ba om", "chùa âng", "chua ang", "trà vinh", "ao ba om"],
    "Văn Thánh Miếu Vĩnh Long": ["văn thánh miếu", "van thanh mieu", "văn thánh", "van thanh", "văn thánh miếu vĩnh long"],
    "Đặc sản Dừa sáp Cầu Kè & Bún nước lèo Trà Vinh": ["dừa sáp", "dua sap", "cầu kè", "cau ke", "dừa sáp cầu kè", "bún suông", "chù ụ"],
    "Làng nổi Tân Lập": ["tân lập", "tan lap", "làng nổi tân lập", "rừng tràm tân lập", "đường xuyên rừng tràm"],
    "Vườn thú Mỹ Quỳnh Safari (Đức Hòa)": ["mỹ quỳnh", "my quynh", "mỹ quỳnh safari", "safari đức hòa", "vườn thú mỹ quỳnh"],
    "Khu bảo tồn Dược liệu Đồng Tháp Mười (Cánh đồng bất tận)": ["cánh đồng bất tận", "canh dong bat tan", "dược liệu", "duoc lieu", "đồng tháp mười", "kbt dược liệu"],
    "Nhà cổ Trăm Cột Cần Đước & Làng nghề làm trống Bình An": ["trăm cột", "tram cot", "cần đước", "can duoc", "trống bình an", "trong binh an", "nhà cổ trăm cột"],
}

# Chi tiết toàn diện cho từng điểm đến trong 39 điểm đến ĐBSCL
DESTINATION_FULL_DETAILS = {
    "Chợ nổi Cái Răng": {
        "dest_name": "Chợ nổi Cái Răng",
        "province": "Thành phố Cần Thơ",
        "source": "https://canthotourism.vn/",
        "canonical_answer": "Chợ nổi Cái Răng là di sản văn hóa phi vật thể quốc gia, biểu tượng văn hóa sông nước đặc trưng bậc nhất của Thành phố Cần Thơ. Chợ họp trên sông Cần Thơ từ 5h00 đến 7h30 sáng hàng ngày, du khách có thể thuê thuyền tại Bến Ninh Kiều hoặc Bến đò An Bình. Thuyền riêng chở 4-6 khách có giá khoảng 350.000đ - 500.000đ/chuyến, vé ghép đoàn từ 80.000đ - 100.000đ/người. Trên sông phục vụ ăn sáng đặc sản hủ tiếu, bún riêu nổi (40.000đ - 50.000đ/tô) và cà phê kho.",
        "address": "Sông Cần Thơ, đường Hai Bà Trưng / Bến đò An Bình, Quận Cái Răng, TP. Cần Thơ",
        "time_hours": "• Chợ bắt đầu họp từ sớm tầm **5h00 - 8h00**, lúc nhộn nhịp và đông vui nhất là khoảng **5h30 - 7h00 sáng**.\n• Bạn nên xuất phát từ Bến Ninh Kiều hoặc bến đò An Bình lúc **5h00 - 5h30 sáng** để kịp đón bình minh tuyệt đẹp trên sông Hậu và ăn sáng hủ tiếu nổi nhé.",
        "ticket_price": "• Tàu ghép đoàn: khoảng **80.000đ - 100.000đ/người**.\n• Thuê tàu riêng: từ **350.000đ - 500.000đ/chuyến** (nhóm 4 - 6 người) hoặc **600.000đ - 800.000đ/chuyến** (đoàn đông 10 - 20 người).\n• Ăn sáng trên ghe: Tô bún riêu, hủ tiếu khoảng **40.000đ - 50.000đ**, cà phê hoặc nước dừa tươi từ **15.000đ - 25.000đ**.",
        "highlights": "• Ngắm nét văn hóa sông nước độc đáo với những 'cây bẹo' treo nông sản trước mũi ghe.\n• Ăn tô bún riêu cua, hủ tiếu nóng hổi ngay trên mạn thuyền dập dềnh sóng nước.\n• Ghé thăm lò hủ tiếu truyền thống ven sông và tự tay thử tráng bánh hủ tiếu ngũ sắc.\n• Mua trái cây miệt vườn tươi rói trực tiếp từ ghe xuồng của bà con thương hồ.",
        "transport": "Từ trung tâm Cần Thơ, bạn ra Bến Ninh Kiều đi thuyền máy khoảng 30 phút là tới chợ, hoặc đi xe máy/taxi lại bến đò An Bình rồi đi đò qua thì gần hơn (mất tầm 10-15 phút).",
        "specialties": "Hủ tiếu Cần Thơ, bún riêu cua sông nước, cà phê kho, các loại trái cây miệt vườn (vú sữa, dâu Hạ Châu, xoài cát).",
        "notes": "Nhớ mặc áo phao an toàn và cầm chắc điện thoại khi chụp hình trên sông nghen."
    },
    "Bến Ninh Kiều & Cầu đi bộ Tình Yêu": {
        "dest_name": "Bến Ninh Kiều & Cầu đi bộ Tình Yêu",
        "province": "Thành phố Cần Thơ",
        "source": "https://canthotourism.vn/",
        "canonical_answer": "Công viên Bến Ninh Kiều và Cầu đi bộ Tình Yêu (cầu đi bộ Cần Thơ) là biểu tượng cảnh quan và không gian văn hóa cộng đồng nổi tiếng của trung tâm TP. Cần Thơ, mở cửa tự do phục vụ người dân và du khách 24/24. Du thuyền ẩm thực trên sông Hậu hoạt động hàng đêm từ 19h00 đến 21h00, du khách vừa ngắm cảnh vừa thưởng thức ẩm thực Nam Bộ và đờn ca tài tử. Giá món ăn gọi theo thực đơn từ 150.000đ - 350.000đ/người.",
        "address": "Đường Hai Bà Trưng, Phường Tân An, Quận Ninh Kiều, TP. Cần Thơ",
        "time_hours": "• Công viên và Cầu đi bộ mở cửa đón khách tự do **cả ngày lẫn đêm (24/24)**.\n• Thời điểm đẹp nhất là từ **17h30 - 22h00** khi phố lên đèn, cầu đi bộ rực rỡ sắc màu và gió sông Hậu mát rượi.\n• Du thuyền ẩm thực sông Hậu hoạt động hàng đêm từ **19h00 - 21h00**.",
        "ticket_price": "• Dạo chơi công viên và cầu đi bộ: **Hoàn toàn miễn phí**.\n• Ăn tối trên du thuyền Cần Thơ: Gọi món theo thực đơn từ **150.000đ - 350.000đ/người** (miễn phí vé lên tàu khi dùng bữa, có biểu diễn đờn ca tài tử).",
        "highlights": "• Dạo bước trên cây cầu uốn lượn hình chữ S ngắm toàn cảnh sông Hậu và cầu Cần Thơ lung linh về đêm.\n• Check-in Tượng đài Bác Hồ trang nghiêm giữa công viên rợp bóng cây xanh.\n• Thưởng thức bữa tối trên du thuyền nghe đờn ca tài tử Nam Bộ bềnh bồng sông nước.\n• Khám phá thiên đường ẩm thực đường phố tại Chợ đêm Ninh Kiều ngay kế bên.",
        "transport": "Nằm ngay trung tâm thành phố, bạn đi bộ hoặc xe máy, taxi từ các khách sạn chỉ mất vài phút.",
        "specialties": "Bánh cống Cần Thơ, nem nướng Cái Răng, ốc nướng tiêu xanh, lẩu mắm cá linh.",
        "notes": "Cuối tuần bến Ninh Kiều rất đông vui, bạn nên gửi xe ở các bãi xe quy định dọc đường Hai Bà Trưng cho an tâm."
    },
    "Cồn Sơn sinh thái": {
        "dest_name": "Cồn Sơn sinh thái",
        "province": "Thành phố Cần Thơ",
        "source": "https://canthotourism.vn/",
        "canonical_answer": "Cồn Sơn là cồn đất phù sa xanh mát nằm giữa sông Hậu thuộc Quận Bình Thủy, TP. Cần Thơ. Du khách đi đò ngang từ Bến đò Cô Bắc sang cồn khoảng 5-7 phút (giá đò 10.000đ - 15.000đ/lượt). Tại Cồn Sơn, du khách trải nghiệm làng bè cá Bảy Bon (massage cá koi), xem biểu diễn 'cá lóc bay' độc đáo và tự tay làm bánh dân gian Nam Bộ. Phí dịch vụ từng điểm trải nghiệm từ 40.000đ - 50.000đ/người.",
        "address": "Sông Hậu, Phường Bùi Hữu Nghĩa, Quận Bình Thủy, TP. Cần Thơ",
        "time_hours": "• Mở cửa đón khách từ **7h30 - 17h00** hàng ngày.\n• Thời điểm lý tưởng nhất: Buổi sáng **8h00 - 11h00** hoặc chiều **14h00 - 16h30** để xem trọn vẹn cữ cá lóc bay và trải nghiệm làm bánh.",
        "ticket_price": "• Đi đò ngang qua cồn từ Bến Cô Bắc: khoảng **10.000đ - 15.000đ/lượt** (chỉ mất 5-7 phút).\n• Thuê tàu đưa đón riêng khứ hồi: tầm **150.000đ - 250.000đ/chuyến**.\n• Phí trải nghiệm từng điểm (vườn trái cây, bè cá Bảy Bon, xem cá lóc bay, tự làm bánh dân gian): từ **40.000đ - 50.000đ/người/điểm**.",
        "highlights": "• Tận mắt xem màn trình diễn 'Cá lóc bay' độc nhất vô nhị chỉ có ở Cồn Sơn.\n• Trải nghiệm massage cá koi siêu thích tại làng bè cá Bảy Bon trên sông Hậu.\n• Tự tay nhào bột, nặn bánh và thưởng thức bánh dân gian Nam Bộ vừa hấp nóng hổi.\n• Đi dạo vườn cây ăn trái trĩu quả quanh năm (nhãn xuồng, bưởi Năm Roi, chôm chôm).",
        "transport": "Từ trung tâm Cần Thơ, bạn chạy theo đường Cách Mạng Tháng 8 khoảng 6km đến Bến đò Cô Bắc (quận Bình Thủy), rồi đi đò ngang sang cồn rất nhanh.",
        "specialties": "Cá lóc nướng trui, lẩu cá linh bông điên điển, bánh lá mít, bánh kẹp cuốn, ốc nướng tiêu.",
        "notes": "Đường trên cồn rợp bóng mát, bạn nên đi giày bệt hoặc dép quai hậu để đi bộ thoải mái nhen."
    },
    "Nhà cổ Bình Thủy": {
        "dest_name": "Nhà cổ Bình Thủy",
        "province": "Thành phố Cần Thơ",
        "source": "https://canthotourism.vn/",
        "canonical_answer": "Nhà cổ Bình Thủy (di tích kiến trúc nghệ thuật cấp quốc gia của gia tộc họ Dương) tọa lạc tại số 144 Bùi Hữu Nghĩa, Phường Bình Thủy, Quận Bình Thủy, TP. Cần Thơ. Ngôi nhà cổ năm gian hai mái theo phong cách Đông - Tây kết hợp xây dựng từ năm 1870. Giá vé vào cổng tham quan là 30.000đ/người, mở cửa hàng ngày từ 7h30 đến 12h00 và 14h00 đến 18h00. Nơi đây từng là phim trường của bộ phim nổi tiếng Người Tình (L'Amant).",
        "address": "Số 144 Bùi Hữu Nghĩa, Phường Bình Thủy, Quận Bình Thủy, TP. Cần Thơ",
        "time_hours": "• Giờ mở cửa: Buổi sáng từ **7h30 - 12h00**, buổi chiều từ **14h00 - 18h00** hàng ngày.\n• Khung giờ chụp ảnh đẹp: Sáng tầm **8h00 - 10h00** hoặc chiều **15h00 - 17h00** khi nắng chiếu qua khung cửa vòm kiểu Pháp lên hình rất thơ.",
        "ticket_price": "• Vé vào cổng tham quan: **30.000đ/người lớn**.\n• Thuê trang phục áo dài cổ phục chụp ảnh: khoảng **50.000đ - 100.000đ/bộ**.",
        "highlights": "• Ngắm nhìn dinh thự cổ 5 gian 2 mái xây dựng từ năm 1870 của gia tộc họ Dương với kiến trúc giao thoa Đông - Tây tuyệt đẹp.\n• Chiêm ngưỡng dàn đồ gỗ lim, bàn ghế cẩn ốc xà cừ tinh xảo và nhiều cổ vật quý giá.\n• Check-in góc cầu thang hình cánh cung và vườn lan nổi tiếng từng là bối cảnh phim 'Người Tình' (L'Amant).",
        "transport": "Cách Bến Ninh Kiều khoảng 5km về hướng Bắc, chạy xe theo đường Cách Mạng Tháng 8 hoặc Bùi Hữu Nghĩa mất chừng 10-15 phút.",
        "specialties": "Bánh mì xíu mại Bình Thủy, hủ tiếu bò kho, chè hoa cau.",
        "notes": "Bạn nhớ mặc trang phục lịch sự khi vào gian thờ chính và không tự ý sờ vào hiện vật cổ nhé."
    },
    "Khu bảo tồn thiên nhiên Lung Ngọc Hoàng": {
        "dest_name": "Khu bảo tồn thiên nhiên Lung Ngọc Hoàng",
        "province": "Thành phố Cần Thơ",
        "source": "https://dulichhaugiang.com.vn/",
        "canonical_answer": "Khu bảo tồn thiên nhiên Lung Ngọc Hoàng tọa lạc tại xã Phương Bình, huyện Phụng Hiệp, tỉnh Hậu Giang (thuộc cụm liên kết du lịch Cần Thơ - Hậu Giang - Sóc Trăng). Đây là 'lá phổi xanh' sinh thái ngập nước nguyên sinh đặc biệt quý giá của vùng ĐBSCL. Du khách đi xuồng len lỏi trong rừng tràm, ngắm hàng trăm loài chim hoang dã. Giá vé tham quan kết hợp đi xuồng máy khoảng 100.000đ - 120.000đ/khách.",
        "address": "Ấp Phương Hòa, xã Phương Bình, huyện Phụng Hiệp, tỉnh Hậu Giang (cụm Cần Thơ)",
        "time_hours": "• Mở cửa đón khách từ **7h30 - 16h30** hàng ngày.\n• Thời điểm đẹp nhất: Mùa nước nổi (tháng 9 đến tháng 11 Âm lịch) khi bèo phủ xanh kín mặt nước và chim trời về tụ hội đông nhất.",
        "ticket_price": "• Vé vào cổng kết hợp đi xuồng máy len lỏi rừng tràm: khoảng **100.000đ - 120.000đ/người**.\n• Đi xe điện ngắm cảnh: khoảng **20.000đ - 30.000đ/lượt**.",
        "highlights": "• Khám phá 'lá phổi xanh' sinh thái ngập nước nguyên sinh quý giá của toàn miền Tây.\n• Ngồi xuồng máy len lỏi qua những dòng kênh xanh ngắt dưới tán rừng tràm cổ thụ bạt ngàn.\n• Lên tháp quan sát ngắm toàn cảnh rừng tràm và hàng nghìn cánh chim hoang dã bay lượn.\n• Thưởng thức bữa trưa dân dã miệt vườn giữa không gian rừng tràm nguyên sơ mát rượi.",
        "transport": "Cách trung tâm Cần Thơ khoảng 40km, bạn đi theo Quốc lộ 1A về hướng Ngã Bảy rồi rẽ vào Tỉnh lộ 928 chạy thêm 10km là tới.",
        "specialties": "Cá lóc đồng nướng trui, đọt choại xào tỏi, lẩu mắm cá đồng, gà đồi thả vườn nướng muối ớt.",
        "notes": "Nên mang theo nón rộng vành, kem chống nắng và một chai xịt chống muỗi nhen."
    },
    "Chợ nổi Ngã Bảy (Phụng Hiệp)": {
        "dest_name": "Chợ nổi Ngã Bảy (Phụng Hiệp)",
        "province": "Thành phố Cần Thơ",
        "source": "https://dulichhaugiang.com.vn/",
        "canonical_answer": "Chợ nổi Ngã Bảy (trước đây thường gọi là Chợ nổi Phụng Hiệp) tọa lạc tại phường Ngã Bảy, TP. Ngã Bảy, tỉnh Hậu Giang. Đây là nơi hội tụ của 7 nhánh kênh sông nổi tiếng miền Tây, gắn liền với bài ca vọng cổ bất hủ 'Tình anh bán chiếu'. Du khách đến đây có thể thuê ghe xuồng dạo quanh các nhánh sông, thăm làng nghề đan cần xé và thưởng thức cam sành múi đỏ ngọt lịm.",
        "address": "Phường Ngã Bảy, TP. Ngã Bảy, tỉnh Hậu Giang (cụm Cần Thơ)",
        "time_hours": "• Chợ họp từ sáng sớm tầm **5h30 - 8h30** hàng ngày.\n• Lúc đông vui và rộn ràng tiếng cười nói nhất là khoảng **6h00 - 7h30 sáng**.",
        "ticket_price": "• Tham quan tự do; thuê ghe xuồng dạo quanh 7 nhánh sông: tầm **150.000đ - 250.000đ/chuyến** (chở 4-6 người).",
        "highlights": "• Khám phá ngã bảy sông huyền thoại - nơi giao cắt của 7 nhánh kênh sông nổi tiếng miền Tây.\n• Thăm làng nghề đan cần xé tre truyền thống của bà con địa phương.\n• Thưởng thức trái cây đặc sản: Cam sành múi đỏ ngọt lịm, chôm chôm Ngã Bảy, bưởi Năm Roi.\n• Tìm về bối cảnh khơi nguồn bài ca bất hủ 'Tình anh bán chiếu' và 'Dạ cổ hoài lang'.",
        "transport": "Cách trung tâm Cần Thơ khoảng 30km theo Quốc lộ 1A về hướng Sóc Trăng, đường nhựa đẹp dễ đi, mất chừng 40-45 phút.",
        "specialties": "Cam sành Ngã Bảy, bưởi da xanh, chôm chôm, bánh xèo bông điên điển, cá thác lác chiên giòn.",
        "notes": "Bạn có thể kết hợp đi Chợ nổi Ngã Bảy buổi sáng rồi ghé Lung Ngọc Hoàng buổi trưa chiều rất tiện đường."
    },
    "Khu văn hóa lịch sử Long Mỹ": {
        "dest_name": "Khu văn hóa lịch sử Long Mỹ",
        "province": "Thành phố Cần Thơ",
        "source": "https://dulichhaugiang.com.vn/",
        "canonical_answer": "Khu di tích lịch sử Chiến thắng Chương Thiện tại xã Vĩnh Viễn, huyện Long Mỹ, tỉnh Hậu Giang là Di tích quốc gia đặc biệt ghi dấu chiến công vang dội của quân và dân miền Tây đánh bại 75 lượt tiểu đoàn địch trong kháng chiến chống Mỹ. Khuôn viên di tích có tượng đài chiến thắng uy nghiêm, nhà trưng bày hiện vật lịch sử và hoa viên xanh mát, mở cửa phục vụ các đoàn khách và học sinh sinh viên hoàn toàn miễn phí.",
        "address": "Ấp 1, xã Vĩnh Viễn, huyện Long Mỹ, tỉnh Hậu Giang (cụm Cần Thơ)",
        "time_hours": "• Mở cửa đón khách từ **7h30 - 17h00** hàng ngày.",
        "ticket_price": "• **Hoàn toàn miễn phí vé vào cổng** cho du khách và các bạn học sinh sinh viên đến dâng hương, tìm hiểu lịch sử.",
        "highlights": "• Di tích quốc gia đặc biệt ghi dấu chiến công đánh bại 75 lượt tiểu đoàn địch của quân và dân miền Tây.\n• Chiêm ngưỡng tượng đài chiến thắng Chương Thiện sừng sững uy nghiêm giữa không gian rộng lớn.\n• Tham quan nhà trưng bày với nhiều hiện vật, vũ khí và hình ảnh sinh động thời kháng chiến.",
        "transport": "Cách Cần Thơ khoảng 60km về phía Tây Nam, đi theo tuyến Quốc lộ 61B đến thị trấn Vĩnh Viễn, huyện Long Mỹ.",
        "specialties": "Cá thác lác Hậu Giang, bún riêu cua đồng Long Mỹ, bánh xèo củ hủ dừa.",
        "notes": "Đây là di tích lịch sử trang nghiêm, bạn nhớ đi nhẹ nói khẽ khi tham quan nhé."
    },
    "Chùa Dơi (Chùa Mahatup)": {
        "dest_name": "Chùa Dơi (Chùa Mahatup)",
        "province": "Thành phố Cần Thơ",
        "source": "https://soctrangtourism.vn/",
        "canonical_answer": "Chùa Dơi (tên chữ Khmer là Wath Mahatup) là Di tích kiến trúc nghệ thuật cấp quốc gia tọa lạc tại đường Văn Ngọc Chính, Phường 3, TP. Sóc Trăng, tỉnh Sóc Trăng. Ngôi chùa Khmer cổ kính bậc nhất Nam Bộ nổi bật với kiến trúc Angkor rực rỡ và khuôn viên rợp bóng cổ thụ, nơi hàng nghìn cá thể dơi ngựa quạ khổng lồ cư ngụ tự nhiên quanh năm. Chùa mở cửa đón khách chiêm bái tự do từ 6h00 đến 18h00 hàng ngày.",
        "address": "Đường Văn Ngọc Chính, Phường 3, TP. Sóc Trăng, tỉnh Sóc Trăng (cụm Cần Thơ)",
        "time_hours": "• Mở cửa đón khách chiêm bái từ **6h00 - 18h00** hàng ngày.\n• Thời điểm ngắm đàn dơi đẹp nhất: Lúc hoàng hôn tầm **17h00 - 17h45** khi hàng nghìn con dơi ngựa khổng lồ bay rợp trời đi kiếm ăn đêm.",
        "ticket_price": "• **Miễn phí vé vào cổng** tham quan chiêm bái chùa.",
        "highlights": "• Ngắm nhìn ngôi chùa Khmer cổ kính bậc nhất Nam Bộ với kiến trúc Angkor kết hợp hoa văn Khmer rực rỡ.\n• Quan sát hàng nghìn chú dơi ngựa quạ khổng lồ treo mình tự nhiên trên các tán cây dầu, cây sao cổ thụ.\n• Chiêm ngưỡng tượng Phật Thích Ca thanh tịnh trên tòa sen và lắng nghe dàn nhạc ngũ âm truyền thống.\n• Tìm hiểu câu chuyện về ngôi mộ heo 5 móng kỳ lạ trong khuôn viên chùa.",
        "transport": "Từ Cần Thơ chạy xe dọc Quốc lộ 1A về hướng Nam khoảng 60km (chừng 1h15p) là tới TP. Sóc Trăng, đi tiếp đường Văn Ngọc Chính là tới chùa.",
        "specialties": "Bánh pía Vũng Thơm, bún nước lèo Sóc Trăng, bánh cóng Đại Tâm, mè láo.",
        "notes": "Bạn nhớ mặc trang phục lịch sự, kín đáo (tránh mặc váy ngắn hoặc áo sát nách) và không gây ồn ào làm kinh động đàn dơi nhé."
    },
    "Chùa Chén Kiểu (Chùa Sà Lôn)": {
        "dest_name": "Chùa Chén Kiểu (Chùa Sà Lôn)",
        "province": "Thành phố Cần Thơ",
        "source": "https://soctrangtourism.vn/",
        "canonical_answer": "Chùa Chén Kiểu (tên Khmer là Wath Sro Loun) tọa lạc ven Quốc lộ 1A thuộc xã Đại Tâm, huyện Mỹ Xuyên, tỉnh Sóc Trăng. Điểm độc đáo của chùa là tường, cột, mái tháp đều được ốp trang trí tỉ mỉ bằng hàng triệu mảnh gốm sứ chén, đĩa kiểu tinh xảo. Trong chùa còn lưu giữ một phần hiện vật cổ quý giá do gia đình Công tử Bạc Liêu từng hiến tặng. Chùa mở cửa đón khách tham quan miễn phí.",
        "address": "Quốc lộ 1A, xã Đại Tâm, huyện Mỹ Xuyên, tỉnh Sóc Trăng (cụm Cần Thơ)",
        "time_hours": "• Mở cửa đón khách từ **6h30 - 18h00** hàng ngày.",
        "ticket_price": "• **Hoàn toàn miễn phí vé vào cổng** tham quan.",
        "highlights": "• Kiến trúc độc nhất vô nhị với toàn bộ tường, cột và mái tháp ốp trang trí tỉ mỉ bằng hàng triệu mảnh chén, đĩa kiểu gốm sứ tinh xảo.\n• Chiêm ngưỡng bộ sưu tập hiện vật quý gồm bộ bàn ghế cẩn xà cừ và giường ngủ mùa đông - mùa hè do gia đình Công tử Bạc Liêu từng hiến tặng.\n• Ngắm các bức tranh tường sinh động kể lại cuộc đời Đức Phật và hàng tượng chim thần Krud nâng đỡ mái chùa.",
        "transport": "Nằm ngay ven Quốc lộ 1A, cách trung tâm TP. Sóc Trăng khoảng 12km về hướng Bạc Liêu, đường đi rất rộng rãi và thuận tiện.",
        "specialties": "Bánh cống Đại Tâm trứ danh ngay gần cổng chùa, bánh pía sầu riêng, bún gỏi dà.",
        "notes": "Chùa có bãi đỗ xe rộng rãi trước cổng; bạn nhớ cởi giày dép để bên ngoài trước khi bước vào chánh điện nhen."
    },
    "Lễ hội Oóc Om Bóc & Đua ghe Ngo": {
        "dest_name": "Lễ hội Oóc Om Bóc & Đua ghe Ngo",
        "province": "Thành phố Cần Thơ",
        "source": "https://soctrangtourism.vn/",
        "canonical_answer": "Lễ hội Oóc Om Bóc và giải Đua ghe Ngo truyền thống của đồng bào Khmer là Di sản văn hóa phi vật thể quốc gia, diễn ra vào dịp Rằm tháng 10 Âm lịch hàng năm trên dòng sông Maspéro và Quảng trường Bạch Đằng, TP. Sóc Trăng. Lễ hội gồm nghi thức cúng trăng tạ ơn thần Nông nghiệp, thả đèn hoa đăng nước (Lôi Protip) và các chặng đua ghe Ngo tranh tài kịch tính giữa các đội ghe chùa Nam Bộ.",
        "address": "Dòng sông Maspéro & Quảng trường Bạch Đằng, Phường 2, TP. Sóc Trăng, tỉnh Sóc Trăng (cụm Cần Thơ)",
        "time_hours": "• Lễ hội diễn ra vào dịp **Rằm tháng 10 Âm lịch** hàng năm (khoảng tháng 11 Dương lịch).\n• Các cuộc đua ghe Ngo sôi động nhất diễn ra vào các buổi sáng và trưa trong 2 ngày chính hội.",
        "ticket_price": "• **Xem tự do miễn phí** dọc suốt hai bên bờ kè sông Maspéro.",
        "highlights": "• Hòa vào không khí lễ hội đua ghe Ngo rực lửa với hàng chục đội ghe tranh tài kịch tính giữa tiếng reo hò náo nức của hàng vạn khán giả.\n• Trải nghiệm nghi thức cúng trăng tạ ơn thần Nông nghiệp và nghi thức đút cốm dẹp cầu mùa màng no ấm.\n• Chiêm ngưỡng lễ thả hoa đăng nước (Lôi Protip) lung linh rực sáng khúc sông Maspéro khi đêm về.",
        "transport": "Nằm ngay trung tâm TP. Sóc Trăng, cách Cần Thơ khoảng 60km theo Quốc lộ 1A.",
        "specialties": "Cốm dẹp trộn dừa nạo, bún nước lèo, bánh pía, bánh in truyền thống Khmer.",
        "notes": "Dịp lễ hội rất đông khách, bạn nên đến sớm chọn chỗ đứng đẹp ven sông và giữ gìn tư trang cẩn thận nhé."
    },
    "Bánh pía Sóc Trăng & Bún nước lèo": {
        "dest_name": "Bánh pía Sóc Trăng & Bún nước lèo",
        "province": "Thành phố Cần Thơ",
        "source": "https://soctrangtourism.vn/",
        "canonical_answer": "Ẩm thực truyền thống tỉnh Sóc Trăng nức tiếng với Bánh pía sầu riêng trứng muối Vũng Thơm (nghề làm bánh pía được công nhận là Di sản văn hóa phi vật thể quốc gia) và tô Bún nước lèo Sóc Trăng nấu từ cá lóc đồng, mắm bò hóc và ngải bún thanh mát. Du khách có thể ghé các trạm dừng chân quy mô lớn như Tân Huê Viên dọc tuyến QL1A xã An Hiệp, huyện Châu Thành hoặc trung tâm TP. Sóc Trăng.",
        "address": "Tuyến QL1A, xã An Hiệp, huyện Châu Thành và trung tâm TP. Sóc Trăng, tỉnh Sóc Trăng (cụm Cần Thơ)",
        "time_hours": "• Các trạm dừng chân và lò bánh pía mở cửa từ **6h00 - 21h30** hàng ngày.\n• Các quán bún nước lèo mở bán từ **6h00 - 21h00**.",
        "ticket_price": "• Bún nước lèo: khoảng **35.000đ - 50.000đ/tô** (đầy ắp cá lóc đồng, tôm đất, thịt quay giòn rụm).\n• Bánh pía sầu riêng trứng muối Vũng Thơm: từ **60.000đ - 120.000đ/cây 4 cái** tùy loại.",
        "highlights": "• Ghé thăm làng nghề làm bánh pía truyền thống Vũng Thơm, xem nghệ nhân cán vỏ bánh ngàn lớp và đóng dấu đỏ.\n• Ghé siêu thị bánh pía Tân Huê Viên với kiến trúc cung đình độc đáo và thưởng thức bánh pía nóng hổi vừa ra lò.\n• Thưởng thức tô Bún nước lèo Sóc Trăng đậm đà nấu từ cá lóc đồng, mắm bò hóc và ngải bún thanh mát ăn kèm rau ghém bắp chuối giòn sần sật.",
        "transport": "Các lò bánh pía lớn nằm dọc tuyến Quốc lộ 1A đoạn từ ngã ba Trà Quýt đến TP. Sóc Trăng, đi ngang qua là thấy ngay.",
        "specialties": "Bánh pía sầu riêng, bánh pía kim sa, bún nước lèo, bún gỏi dà, lạp xưởng Mai Quế Lộ.",
        "notes": "Bánh pía tươi truyền thống không chất bảo quản nên dùng ngon nhất trong 15-30 ngày kể từ ngày sản xuất."
    },
    "Rừng tràm Trà Sư": {
        "dest_name": "Rừng tràm Trà Sư",
        "province": "Tỉnh An Giang",
        "source": "https://angiang.gov.vn/vi/du-lich",
        "canonical_answer": "Rừng tràm Trà Sư tọa lạc tại ấp Văn Trà, xã Văn Giáo, thị xã Tịnh Biên, tỉnh An Giang. Khu rừng tràm ngập nước có diện tích 845 ha với hệ sinh thái bèo cám xanh mướt và chim nước trù phú. Giá vé trọn gói vào cổng kết hợp đi xuồng chèo và tắc ráng máy là 200.000đ/người. Cầu tre vạn bước xuyên rừng dài nhất Việt Nam là điểm check-in hấp dẫn. Mùa nước nổi từ tháng 9 đến tháng 11 là thời điểm đẹp nhất.",
        "address": "Ấp Văn Trà, xã Văn Giáo, thị xã Tịnh Biên, tỉnh An Giang",
        "time_hours": "Mở cửa từ 7h00 - 17h15 hàng ngày. Đi đẹp nhất lúc 7h00 - 9h00 sáng khi sương tan và chim đi ăn.",
        "ticket_price": "Vé trọn gói xuồng chèo + tắc ráng + cầu tre: tầm 150.000đ - 200.000đ/người.",
        "highlights": "Đi cầu tre vạn bước xuyên rừng, ngồi tắc ráng lướt trên thảm bèo xanh mướt mát, lên đài quan sát ngắm toàn cảnh.",
        "transport": "Từ Châu Đốc đi theo QL91 về hướng Tịnh Biên khoảng 30km.",
        "specialties": "Gà đốt Ô Thum, cá lóc nướng trui, lẩu mắm Châu Đốc.",
        "notes": "Bạn nên mặc trang phục thoải mái, mang theo nón nhen."
    },
    "Miếu Bà Chúa Xứ Núi Sam & Cáp treo Núi Sam": {
        "dest_name": "Miếu Bà Chúa Xứ Núi Sam & Cáp treo Núi Sam",
        "province": "Tỉnh An Giang",
        "source": "https://angiang.gov.vn/vi/du-lich",
        "canonical_answer": "Miếu Bà Chúa Xứ Núi Sam và quần thể di tích danh thắng Núi Sam tọa lạc tại khóm Vĩnh Tây, phường Núi Sam, TP. Châu Đốc, tỉnh An Giang. Đây là trung tâm hành hương tâm linh lớn nhất vùng Nam Bộ, mở cửa 24/24 đón phật tử. Lễ hội Vía Bà Chúa Xứ Núi Sam là Di sản văn hóa phi vật thể quốc gia (từ 22 đến 27 tháng 4 Âm lịch). Du khách có thể đi cáp treo Núi Sam (vé khứ hồi 150.000đ/người lớn) lên đỉnh viếng bệ đá Bà ngự.",
        "address": "Đường Châu Thị Tế, khóm Vĩnh Tây, phường Núi Sam, TP. Châu Đốc, tỉnh An Giang",
        "time_hours": "Miếu mở cửa đón khách 24/24. Cáp treo chạy từ 6h30 - 21h00.",
        "ticket_price": "Miễn phí vé vào miếu. Vé cáp treo lên đỉnh Núi Sam 150.000đ/khứ hồi.",
        "highlights": "Chiêm bái tượng Bà Chúa Xứ linh thiêng, viếng Lăng Thoại Ngọc Hầu và ngắm toàn cảnh biên giới từ đỉnh Núi Sam.",
        "transport": "Cách TP. Long Xuyên khoảng 60km, cách Cần Thơ chừng 115km.",
        "specialties": "Bò bảy món Núi Sam, bún cá Châu Đốc, mắm thái Châu Đốc.",
        "notes": "Bạn nên mặc trang phục thoải mái, mang theo nón nhen."
    },
    "Thành phố đảo Phú Quốc": {
        "dest_name": "Thành phố đảo Phú Quốc",
        "province": "Tỉnh An Giang",
        "source": "https://dulichkiengiang.gov.vn/",
        "canonical_answer": "Thành phố đảo Phú Quốc thuộc tỉnh Kiên Giang (cụm du lịch An Giang - Kiên Giang) là thành phố đảo đầu tiên của Việt Nam và trung tâm nghỉ dưỡng biển đảo quốc tế. Đảo ngọc sở hữu các bãi biển tuyệt đẹp như Bãi Sao, Bãi Khem, quần đảo An Thới. Tuyến cáp treo Hòn Thơm 3 dây vượt biển dài nhất thế giới có giá vé từ 650.000đ - 700.000đ/người. Phía Bắc đảo có Safari Phú Quốc và Grand World mở cửa 24/7.",
        "address": "TP. Phú Quốc, tỉnh Kiên Giang (cụm An Giang)",
        "time_hours": "Mở cửa đón khách quanh năm. Cáp treo Hòn Thơm chạy từ 9h00 - 17h00.",
        "ticket_price": "Cáp treo Hòn Thơm khoảng 650.000đ - 700.000đ/vé. Grand World mở cửa tự do 24/7.",
        "highlights": "Tắm biển Bãi Sao, Bãi Khem nước trong vắt; đi cáp treo 3 dây vượt biển dài nhất thế giới; vui chơi Safari và Grand World.",
        "transport": "Đi tàu cao tốc từ Rạch Giá/Hà Tiên hoặc bay thẳng tới sân bay quốc tế Phú Quốc.",
        "specialties": "Gỏi cá trích, bún quậy Kiến Xây, ghẹ Hàm Ninh, hải mã.",
        "notes": "Bạn nên mặc trang phục thoải mái, mang theo nón nhen."
    },
    "Quần đảo Nam Du & Quần đảo Bà Lụa": {
        "dest_name": "Quần đảo Nam Du & Quần đảo Bà Lụa",
        "province": "Tỉnh An Giang",
        "source": "https://dulichkiengiang.gov.vn/",
        "canonical_answer": "Quần đảo Nam Du (thuộc xã An Sơn & Nam Du, huyện Kiên Hải) và Quần đảo Bà Lụa (xã Sơn Hải, huyện Kiên Lương), tỉnh Kiên Giang là các điểm đến biển đảo hoang sơ tuyệt đẹp. Nam Du gồm 21 hòn đảo lớn nhỏ với Bãi Cây Mến nước biển ngọc bích. Tàu cao tốc xuất phát từ bến Rạch Giá đi Nam Du mất khoảng 2 giờ (giá vé 250.000đ - 290.000đ/lượt). Du khách lưu ý người nước ngoài cần giấy phép biên phòng ra đảo.",
        "address": "Xã An Sơn, huyện Kiên Hải & xã Sơn Hải, huyện Kiên Lương, tỉnh Kiên Giang (cụm An Giang)",
        "time_hours": "Đẹp nhất mùa biển êm từ tháng 12 đến tháng 5 năm sau.",
        "ticket_price": "Tàu cao tốc Rạch Giá - Nam Du: khoảng 250.000đ - 290.000đ/lượt.",
        "highlights": "Tắm biển Bãi Cây Mến cát trắng nước xanh ngọc, lặn ngắm san hô Hòn Dầu, ngắm hoàng hôn Hòn Mấu.",
        "transport": "Đi tàu cao tốc từ bến tàu Rạch Giá mất khoảng 2 tiếng ra đảo.",
        "specialties": "Nhum biển nướng mỡ hành, cá xương xanh nướng bẹ chuối.",
        "notes": "Bạn nên mặc trang phục thoải mái, mang theo nón nhen."
    },
    "Thành phố Hà Tiên thập cảnh": {
        "dest_name": "Thành phố Hà Tiên thập cảnh",
        "province": "Tỉnh An Giang",
        "source": "https://dulichkiengiang.gov.vn/",
        "canonical_answer": "Thành phố Hà Tiên thuộc tỉnh Kiên Giang nổi tiếng với 'Hà Tiên thập cảnh' gắn liền công lao khai mở của dòng họ Mạc Cửu. Các di tích và thắng cảnh tiêu biểu gồm Di tích Lăng Mạc Cửu (phường Bình San), Thạch Động (gắn truyền thuyết Thạch Sanh - vé 20.000đ/người), Di tích Chùa Hang và bãi biển Mũi Nai (phường Pháo Đài).",
        "address": "Phường Bình San & phường Pháo Đài, TP. Hà Tiên, tỉnh Kiên Giang (cụm An Giang)",
        "time_hours": "Mở cửa tham quan từ 7h00 - 18h00 hàng ngày.",
        "ticket_price": "Vé Thạch Động 20.000đ/người, vé biển Mũi Nai 20.000đ/người.",
        "highlights": "Tham quan Thạch Động gắn với truyền thuyết Thạch Sanh, viếng Lăng Mạc Cửu, tắm biển Mũi Nai, ngắm cảnh Chùa Hang.",
        "transport": "Từ TP. Rạch Giá đi theo QL80 khoảng 90km là đến Hà Tiên.",
        "specialties": "Bún kèn Hà Tiên, hủ tiếu hấp, gỏi cà xỉu muối.",
        "notes": "Bạn nên mặc trang phục thoải mái, mang theo nón nhen."
    },
    "Vùng Bảy Núi Thất Sơn & Hồ Tà Pạ": {
        "dest_name": "Vùng Bảy Núi Thất Sơn & Hồ Tà Pạ",
        "province": "Tỉnh An Giang",
        "source": "https://angiang.gov.vn/vi/du-lich",
        "canonical_answer": "Quần thể danh thắng Vùng Bảy Núi Thất Sơn và hồ Tà Pạ nằm tại xã Núi Tô, huyện Tri Tôn, tỉnh An Giang. Hồ Tà Pạ là hồ nước trong vắt trên vách núi đá vôi, được mệnh danh là 'Tuyệt Tình Cốc' của miền Tây, mở cửa tự do. Du khách kết hợp viếng Chùa Tà Pạ (Chùa Chưn-Kôm) kiến trúc Phật giáo Nam tông Khmer trên đỉnh đồi và thưởng thức gà đốt Ô Thum lá chúc trứ danh.",
        "address": "Xã Núi Tô & xã Ô Lâm, huyện Tri Tôn, tỉnh An Giang",
        "time_hours": "Mở cửa tự do cả ngày. Đẹp nhất vào sáng sớm hoặc lúc chiều tà.",
        "ticket_price": "Tham quan Hồ Tà Pạ và Chùa Tà Pạ hoàn toàn miễn phí.",
        "highlights": "Check-in hồ nước trong vắt trên vách đá ('Tuyệt Tình Cốc miền Tây'), viếng Chùa Khmer Tà Pạ trên núi, ăn gà đốt lá chúc.",
        "transport": "Từ Long Xuyên chạy theo ĐT941 về Tri Tôn khoảng 60km.",
        "specialties": "Gà đốt lá chúc Ô Thum, ếch nướng nhồi thịt, bánh bò thốt nốt.",
        "notes": "Bạn nên mặc trang phục thoải mái, mang theo nón nhen."
    },
    "Khu du lịch Quốc gia Mũi Cà Mau & Cột mốc Tọa độ GPS 0001": {
        "dest_name": "Khu du lịch Quốc gia Mũi Cà Mau & Cột mốc Tọa độ GPS 0001",
        "province": "Tỉnh Cà Mau",
        "source": "https://dulichcamau.info/",
        "canonical_answer": "Khu du lịch Quốc gia Mũi Cà Mau tọa lạc tại ấp Mũi, xã Đất Mũi, huyện Ngọc Hiển, tỉnh Cà Mau. Đây là điểm cực Nam thiêng liêng của Tổ quốc, nơi ngắm cả mặt trời mọc và lặn trên biển. Du khách đến đây check-in Mốc tọa độ quốc gia GPS 0001, Biểu tượng con tàu Mũi Cà Mau, Cột cờ Hà Nội tại Đất Mũi và điểm cuối đường Hồ Chí Minh (Km 2436). Giá vé vào cổng là 30.000đ/người lớn.",
        "address": "Ấp Mũi, xã Đất Mũi, huyện Ngọc Hiển, tỉnh Cà Mau",
        "time_hours": "Mở cửa từ 7h00 - 17h30 hàng ngày.",
        "ticket_price": "Vé cổng 30.000đ/người lớn. Cano xuyên rừng đước bãi bồi từ 600k - 1.200k/chuyến.",
        "highlights": "Chạm tay vào Cột mốc tọa độ GPS 0001 điểm cực Nam Tổ quốc, check-in Cột cờ Hà Nội tại Đất Mũi, đi cano xuyên rừng ngập mặn.",
        "transport": "Từ TP. Cà Mau chạy theo đường Hồ Chí Minh thẳng một mạch tới Đất Mũi khoảng 100km.",
        "specialties": "Cua Cà Mau Năm Căn, vọp nướng mỡ hành, cá thòi lòi nướng muối ớt.",
        "notes": "Bạn nên mặc trang phục thoải mái, mang theo nón nhen."
    },
    "Vườn quốc gia U Minh Hạ": {
        "dest_name": "Vườn quốc gia U Minh Hạ",
        "province": "Tỉnh Cà Mau",
        "source": "https://dulichcamau.info/",
        "canonical_answer": "Vườn quốc gia U Minh Hạ có diện tích trên 8.285 ha, nằm trên địa bàn xã Trần Hợi (huyện Trần Văn Thời) và xã Khánh Lâm (huyện U Minh), tỉnh Cà Mau. Nơi đây bảo tồn hệ sinh thái rừng tràm ngập than bùn nguyên sơ độc đáo. Hoạt động đặc sắc gồm trải nghiệm theo chân thợ rừng đi gác kèo ong lấy mật hoa tràm, câu cá đồng và thưởng thức cá lóc nướng trui cuốn lá sen non. Vé cổng tham quan 20.000đ/người.",
        "address": "Ấp Vồ Dơi, xã Trần Hợi, huyện Trần Văn Thời & huyện U Minh, tỉnh Cà Mau",
        "time_hours": "Mở cửa từ 7h00 - 17h00 hàng ngày.",
        "ticket_price": "Vé cổng 20.000đ - 30.000đ/người. Thuê vỏ lãi tham quan rừng khoảng 150.000đ/người.",
        "highlights": "Theo chân thợ rừng đi gác kèo ong lấy mật nguyên chất, câu cá đồng trong rừng tràm than bùn nguyên sơ.",
        "transport": "Cách TP. Cà Mau khoảng 40km về hướng Tây Bắc.",
        "specialties": "Cá lóc nướng trui cuốn lá sen non, lẩu mắm cá đồng U Minh, mật ong hoa tràm.",
        "notes": "Bạn nên mặc trang phục thoải mái, mang theo nón nhen."
    },
    "Cánh đồng Điện gió Bạc Liêu (Nhà máy điện gió ven biển)": {
        "dest_name": "Cánh đồng Điện gió Bạc Liêu (Nhà máy điện gió ven biển)",
        "province": "Tỉnh Cà Mau",
        "source": "https://dulichbaclieu.gov.vn/",
        "canonical_answer": "Cánh đồng điện gió Bạc Liêu (Nhà máy điện gió Bạc Liêu) tọa lạc tại ấp Biển Đông A, xã Vĩnh Trạch Đông, TP. Bạc Liêu, tỉnh Bạc Liêu. Dự án điện gió ven biển đầu tiên tại Việt Nam với 62 trụ turbine gió khổng lồ vươn cao trên vùng biển bãi bồi phù sa. Cầu dẫn bê tông ra biển là điểm check-in tuyệt đẹp lúc bình minh hoặc hoàng hôn. Giá vé tham quan cầu dẫn: 30.000đ/người lớn.",
        "address": "Ấp Biển Đông A, xã Vĩnh Trạch Đông, TP. Bạc Liêu, tỉnh Bạc Liêu (cụm Cà Mau)",
        "time_hours": "Mở cửa từ 6h00 - 18h00 hàng ngày. Đẹp nhất lúc bình minh 6h00 và hoàng hôn 17h00.",
        "ticket_price": "Vé tham quan cầu dẫn ra biển: khoảng 30.000đ - 40.000đ/người.",
        "highlights": "Đi dạo trên cầu gỗ ngắm hàng chục cánh quạt tuabin gió khổng lồ vươn ra biển Đông chụp ảnh siêu nghệ thuật.",
        "transport": "Cách trung tâm TP. Bạc Liêu khoảng 20km theo đường Cao Văn Lầu.",
        "specialties": "Bánh xèo Giồng Nhãn, bún bò cay Bạc Liêu.",
        "notes": "Bạn nên mặc trang phục thoải mái, mang theo nón nhen."
    },
    "Nhà Công tử Bạc Liêu & Quảng trường Hùng Vương": {
        "dest_name": "Nhà Công tử Bạc Liêu & Quảng trường Hùng Vương",
        "province": "Tỉnh Cà Mau",
        "source": "https://dulichbaclieu.gov.vn/",
        "canonical_answer": "Di tích kiến trúc nghệ thuật Dinh thự Công tử Bạc Liêu tọa lạc tại số 13 Điện Biên Phủ, Phường 3, TP. Bạc Liêu, tỉnh Bạc Liêu. Ngôi biệt thự phong cách Pháp xây dựng năm 1919 với toàn bộ vật liệu nhập từ Paris của gia đình ông Trần Trinh Trạch. Vé vào cổng: 30.000đ/người lớn. Cách đó không xa là Quảng trường Hùng Vương (Phường 1) với biểu tượng Cây Đàn Kìm cách điệu cao 18,6m và Nhà hát Cao Văn Lầu 3 nón lá.",
        "address": "Số 13 Điện Biên Phủ, Phường 3 & Quảng trường Hùng Vương, Phường 1, TP. Bạc Liêu, tỉnh Bạc Liêu (cụm Cà Mau)",
        "time_hours": "Mở cửa từ 7h30 - 17h00 hàng ngày.",
        "ticket_price": "Vé vào cổng tham quan dinh thự: 30.000đ/người lớn.",
        "highlights": "Chiêm ngưỡng kiến trúc dinh thự Pháp cổ kính tráng lệ, lắng nghe những giai thoại nổi tiếng thời Nam Kỳ lục tỉnh.",
        "transport": "Tọa lạc ngay trung tâm TP. Bạc Liêu, đường Điện Biên Phủ.",
        "specialties": "Bún nước lèo, bánh tằm bì Bạc Liêu, lẩu mắm.",
        "notes": "Bạn nên mặc trang phục thoải mái, mang theo nón nhen."
    },
    "Nhà thờ Tắc Sậy (Cha Diệp) & Mộ Cha Trương Bửu Diệp": {
        "dest_name": "Nhà thờ Tắc Sậy (Cha Diệp) & Mộ Cha Trương Bửu Diệp",
        "province": "Tỉnh Cà Mau",
        "source": "https://dulichbaclieu.gov.vn/",
        "canonical_answer": "Nhà thờ Tắc Sậy (Trung tâm Hành hương Thánh Phanxicô Xaviê Trương Bửu Diệp) tọa lạc trên tuyến Quốc lộ 1A thuộc ấp 2, xã Tân Phong, thị xã Giá Rai, tỉnh Bạc Liêu. Đây là trung tâm hành hương Công giáo nổi tiếng linh thiêng thu hút hàng triệu du khách và tín đồ thập phương đến viếng phần mộ Cha Diệp cầu bình an. Nhà thờ mở cửa 24/24 hoàn toàn miễn phí.",
        "address": "Ấp 2, xã Tân Phong, thị xã Giá Rai, tỉnh Bạc Liêu (cụm Cà Mau)",
        "time_hours": "Mở cửa 24/24 đón khách hành hương. Giờ lễ chính: 5h00, 9h00, 17h00.",
        "ticket_price": "Hoàn toàn miễn phí vé vào cổng và nơi nghỉ chân cho du khách.",
        "highlights": "Viếng mộ Cha Trương Bửu Diệp cầu bình an, chiêm ngưỡng kiến trúc thánh đường uy nghiêm tráng lệ.",
        "transport": "Nằm ngay cạnh Quốc lộ 1A đoạn từ Bạc Liêu đi Cà Mau.",
        "specialties": "Bánh củ cải Bạc Liêu, bún xào nem nướng.",
        "notes": "Bạn nên mặc trang phục thoải mái, mang theo nón nhen."
    },
    "Cua Cà Mau Năm Căn": {
        "dest_name": "Cua Cà Mau Năm Căn",
        "province": "Tỉnh Cà Mau",
        "source": "https://dulichcamau.info/",
        "canonical_answer": "Cua biển Cà Mau (thương hiệu chỉ dẫn địa lý tập trung tại huyện Năm Căn, huyện Đầm Dơi, huyện Ngọc Hiển) được đánh giá là loại cua biển ngon, chắc thịt và béo ngậy nhất Việt Nam nhờ sinh thái rừng ngập mặn dồi dào thức ăn tự nhiên. Các loại nổi tiếng gồm cua gạch son, cua y, cua cốm (hai da). Du khách có thể thưởng thức cua tươi sống tại thị trấn Năm Căn hoặc các nhà hàng ẩm thực tại TP. Cà Mau.",
        "address": "Thị trấn Năm Căn, huyện Năm Căn và huyện Đầm Dơi, tỉnh Cà Mau",
        "time_hours": "Các quán ăn hải sản mở cửa từ 8h00 - 22h00.",
        "ticket_price": "Cua thịt từ 250.000đ - 400.000đ/kg; cua gạch từ 450.000đ - 650.000đ/kg.",
        "highlights": "Thưởng thức cua biển tự nhiên thịt chắc ngọt đậm đà và gạch béo ngậy ngon nức tiếng cả nước.",
        "transport": "Thưởng thức tại thị trấn Năm Căn hoặc các nhà hàng tại TP. Cà Mau.",
        "specialties": "Cua rang me, cua luộc nước dừa, cua nướng than hồng, lẩu cua đồng.",
        "notes": "Bạn nên mặc trang phục thoải mái, mang theo nón nhen."
    },
    "Làng hoa kiểng Sa Đéc": {
        "dest_name": "Làng hoa kiểng Sa Đéc",
        "province": "Tỉnh Đồng Tháp",
        "source": "https://dongthap.gov.vn/",
        "canonical_answer": "Làng hoa kiểng Sa Đéc (làng hoa Tân Quy Đông) tọa lạc tại phường Tân Quy Đông, TP. Sa Đéc, tỉnh Đồng Tháp. Làng nghề truyền thống hơn 300 năm tuổi với phương thức trồng hoa trên giàn tre/sắt ngập nước độc đáo, nông dân chèo xuồng chăm sóc hoa. Tuyến đường hoa chính tham quan tự do, các khu điểm check-in chuyên đề như Cánh đồng hoa hồng, Happyland có vé khoảng 40.000đ - 50.000đ/người.",
        "address": "Đường Hoa Sa Đéc, phường Tân Quy Đông, TP. Sa Đéc, tỉnh Đồng Tháp",
        "time_hours": "Mở cửa tự do cả ngày từ 6h00 - 18h00. Rực rỡ nhất vào tháng Chạp giáp Tết.",
        "ticket_price": "Tuyến đường chính miễn phí. Vé vào các điểm check-in chuyên đề khoảng 40.000đ - 50.000đ/người.",
        "highlights": "Ngắm hàng nghìn loài hoa nở rực rỡ trên các giàn tre ngập nước, chụp ảnh tại Happyland và vườn hoa Tư Tôn.",
        "transport": "Cách TP. Cao Lãnh 30km, cách TP. Cần Thơ khoảng 40km.",
        "specialties": "Hủ tiếu Sa Đéc, nem Lai Vung, bánh phồng tôm Sa Giang.",
        "notes": "Bạn nên mặc trang phục thoải mái, mang theo nón nhen."
    },
    "Vườn quốc gia Tràm Chim (Tam Nông)": {
        "dest_name": "Vườn quốc gia Tràm Chim (Tam Nông)",
        "province": "Tỉnh Đồng Tháp",
        "source": "https://dongthap.gov.vn/",
        "canonical_answer": "Vườn quốc gia Tràm Chim tọa lạc tại thị trấn Tràm Chim, huyện Tam Nông, tỉnh Đồng Tháp. Đây là Khu Ramsar ngập nước thứ 2.000 của thế giới và thứ 4 của Việt Nam, nơi lưu trú của loài sếu đầu đỏ quý hiếm. Vé vào cổng tham quan là 20.000đ/người, tour tàu tắc ráng tuyến ngắn (12km) 500.000đ/thuyền (chở 10 khách), tuyến dài (21km) 800.000đ/thuyền ngắm đồng sen, cỏ năn ngút ngàn.",
        "address": "Khóm 4, thị trấn Tràm Chim, huyện Tam Nông, tỉnh Đồng Tháp",
        "time_hours": "Mở cửa từ 7h00 - 17h00 hàng ngày. Mùa ngắm sếu: tháng 1 đến tháng 5.",
        "ticket_price": "Vé cổng 20.000đ/người. Thuê tàu tắc ráng tuyến ngắn 500k, tuyến dài 800k/thuyền 10 khách.",
        "highlights": "Khu Ramsar thứ 2.000 của thế giới, ngắm sếu đầu đỏ quý hiếm, chèo xuồng giữa cánh đồng sen và cỏ năn ngút ngàn.",
        "transport": "Cách TP. Cao Lãnh khoảng 45km theo tuyến ĐT844.",
        "specialties": "Cá lóc nướng trui cuốn lá sen non, lẩu hoa đồng nội miền Tây.",
        "notes": "Bạn nên mặc trang phục thoải mái, mang theo nón nhen."
    },
    "Khu di tích lịch sử Xẻo Quýt": {
        "dest_name": "Khu di tích lịch sử Xẻo Quýt",
        "province": "Tỉnh Đồng Tháp",
        "source": "https://dongthap.gov.vn/",
        "canonical_answer": "Khu di tích lịch sử quốc gia Xẻo Quýt nằm trên địa bàn ấp 4, xã Mỹ Long và xã Mỹ Hiệp, huyện Cao Lãnh, tỉnh Đồng Tháp. Đây từng là căn cứ kháng chiến kiên cường của Tỉnh ủy Kiến Phong ẩn mình trong rừng tràm nguyên sinh rậm rạp. Du khách trải nghiệm ngồi xuồng ba lá do các cô giao liên áo bà ba chèo len lỏi dưới tán tràm (vé cổng 20.000đ, vé xuồng chèo 20.000đ/khách) thăm hầm bí mật chữ L và công sự chiến đấu.",
        "address": "Ấp 4, xã Mỹ Long & xã Mỹ Hiệp, huyện Cao Lãnh, tỉnh Đồng Tháp",
        "time_hours": "Mở cửa từ 7h30 - 17h00 hàng ngày.",
        "ticket_price": "Vé vào cổng 20.000đ/người. Chèo xuồng ba lá len lỏi trong rừng tràm: 20.000đ/lượt.",
        "highlights": "Tham quan căn cứ kháng chiến kiên cường ẩn mình trong rừng tràm nguyên sinh râm mát.",
        "transport": "Cách trung tâm TP. Cao Lãnh khoảng 30km theo hướng Mỹ Hiệp.",
        "specialties": "Cơm nắm muối mè, ốc bươu hấp tiêu, cá rô kho tộ.",
        "notes": "Bạn nên mặc trang phục thoải mái, mang theo nón nhen."
    },
    "Chợ nổi Cái Bè & Chùa Vĩnh Tràng": {
        "dest_name": "Chợ nổi Cái Bè & Chùa Vĩnh Tràng",
        "province": "Tỉnh Đồng Tháp",
        "source": "https://www.dulichtiengiang.com.vn/",
        "canonical_answer": "Di tích kiến trúc nghệ thuật Chùa Vĩnh Tràng tọa lạc tại đường Nguyễn Trung Trực, ấp Mỹ An, xã Mỹ Phong, TP. Mỹ Tho, tỉnh Tiền Giang. Đây là ngôi cổ tự lớn nhất Tiền Giang với kiến trúc giao thoa Á - Âu lộng lẫy và tượng Phật khổng lồ (mở cửa tự do). Cùng tuyến du lịch, du khách ghé thăm Chợ nổi Cái Bè (thị trấn Cái Bè, huyện Cái Bè) họp trên ngã ba sông Tiền giao thoa giữa Tiền Giang, Bến Tre và Vĩnh Long.",
        "address": "Thị trấn Cái Bè, huyện Cái Bè & xã Mỹ Phong, TP. Mỹ Tho, tỉnh Tiền Giang (cụm Đồng Tháp)",
        "time_hours": "Chợ nổi họp 5h30 - 8h00 sáng. Chùa Vĩnh Tràng mở cửa từ 6h30 - 18h00.",
        "ticket_price": "Chùa Vĩnh Tràng miễn phí. Thuê thuyền tham quan chợ nổi Cái Bè tầm 300k - 500k/thuyền.",
        "highlights": "Chiêm bái Chùa Vĩnh Tràng kiến trúc giao thoa Á - Âu lộng lẫy và trải nghiệm chợ nổi ngã ba sông Tiền.",
        "transport": "Nằm ngay trục Quốc lộ 1A cửa ngõ miền Tây, giao thông rất thuận tiện.",
        "specialties": "Hủ tiếu Mỹ Tho, kẹo dừa, bánh giá Chợ Gạo.",
        "notes": "Bạn nên mặc trang phục thoải mái, mang theo nón nhen."
    },
    "Cù lao Thới Sơn (Cồn Lân)": {
        "dest_name": "Cù lao Thới Sơn (Cồn Lân)",
        "province": "Tỉnh Đồng Tháp",
        "source": "https://www.dulichtiengiang.com.vn/",
        "canonical_answer": "Cù lao Thới Sơn (còn gọi là cồn Lân) nằm trên sông Tiền thuộc địa phận xã Thới Sơn, TP. Mỹ Tho, tỉnh Tiền Giang. Du khách đi tàu từ Bến tàu du lịch Mỹ Tho (số 8 đường 30/4) sang cù lao. Tour trọn gói (khoảng 100.000đ - 120.000đ/người) bao gồm: đi xe ngựa đường làng, nghe đờn ca tài tử ăn trái cây bốn mùa, uống trà mật ong hoa nhãn và chèo xuồng ba lá trong rạch dừa nước rợp bóng.",
        "address": "Cù lao Thới Sơn, xã Thới Sơn, TP. Mỹ Tho, tỉnh Tiền Giang (cụm Đồng Tháp)",
        "time_hours": "Mở cửa đón khách từ 7h30 - 17h30 hàng ngày.",
        "ticket_price": "Tour trọn gói dạo cồn (thuyền lớn, đò chèo, uống trà mật ong, nghe đờn ca tài tử): tầm 100k - 150k/khách.",
        "highlights": "Ngồi xuồng ba lá chèo dưới rặng dừa nước rợp bóng, thưởng trà mật ong hoa nhãn, nghe đờn ca tài tử miệt vườn.",
        "transport": "Đi thuyền từ Bến tàu du lịch 30/4 TP. Mỹ Tho sang cù lao chỉ mất chừng 10 phút.",
        "specialties": "Cá tai tượng chiên xù cuốn bánh tráng, gỏi ngó sen tôm thịt.",
        "notes": "Bạn nên mặc trang phục thoải mái, mang theo nón nhen."
    },
    "Trại rắn Đồng Tâm": {
        "dest_name": "Trại rắn Đồng Tâm",
        "province": "Tỉnh Đồng Tháp",
        "source": "https://www.dulichtiengiang.com.vn/",
        "canonical_answer": "Trại rắn Đồng Tâm (Trung tâm nuôi trồng nghiên cứu chế biến dược liệu Quân khu 9) tọa lạc tại xã Bình Đức, huyện Châu Thành, tỉnh Tiền Giang. Đây là 'bảo tàng rắn' lớn nhất Việt Nam với hơn 50 loài rắn quý hiếm, mở cửa từ 7h00 đến 17h00 hàng ngày. Giá vé vào cổng: người lớn 50.000đ/vé, trẻ em 30.000đ/vé. Nơi đây có bán các loại dược phẩm cao trăn, nọc rắn xoa bóp trị phong thấp.",
        "address": "Xã Bình Đức, huyện Châu Thành, tỉnh Tiền Giang (cụm Đồng Tháp)",
        "time_hours": "Mở cửa từ 7h00 - 17h00 hàng ngày.",
        "ticket_price": "Vé vào cổng: Người lớn 50.000đ/vé, trẻ em 30.000đ/vé.",
        "highlights": "Khám phá bảo tàng rắn lớn nhất Việt Nam với hơn 50 loài rắn quý hiếm và trung tâm nghiên cứu dược liệu.",
        "transport": "Cách trung tâm TP. Mỹ Tho khoảng 9km theo đường Lê Văn Duyệt.",
        "specialties": "Dược phẩm cao trăn, nọc rắn xoa bóp, lẩu cá bèo.",
        "notes": "Bạn nên mặc trang phục thoải mái, mang theo nón nhen."
    },
    "Cù lao An Bình & Làng gốm Mang Thít": {
        "dest_name": "Cù lao An Bình & Làng gốm Mang Thít",
        "province": "Tỉnh Vĩnh Long",
        "source": "https://vinhlongtourist.vn/vi/home",
        "canonical_answer": "Cù lao An Bình (xã An Bình, huyện Long Hồ) và Di sản đương đại Làng lò gạch gốm Mang Thít (dọc sông Cổ Chiên, huyện Mang Thít) là các điểm du lịch đặc sắc của tỉnh Vĩnh Long. Du khách qua cù lao bằng phà An Bình (4.000đ/lượt xe máy), đạp xe len lỏi vườn chôm chôm, nhãn xuồng và trải nghiệm homestay miệt vườn. Làng gốm Mang Thít với hàng nghìn lò gạch hình chóp đỏ rực cổ kính là di sản độc nhất miền Tây.",
        "address": "Xã An Bình, huyện Long Hồ & ven sông Cổ Chiên, huyện Mang Thít, tỉnh Vĩnh Long",
        "time_hours": "Phà chạy liên tục từ 5h00 - 21h00. Nhà vườn mở cửa từ 7h30 - 17h30.",
        "ticket_price": "Vé vào vườn bao bụng từ 40.000đ - 60.000đ/người. Tham quan làng gốm tự do.",
        "highlights": "Thưởng thức trái cây chín bao bụng tại vườn; check-in 'vương quốc gốm đỏ' với hàng nghìn lò gạch ven sông Cổ Chiên.",
        "transport": "Đi phà An Bình từ TP. Vĩnh Long sang cù lao chỉ mất 5 phút.",
        "specialties": "Cá tai tượng chiên xù cuốn bánh tráng, chôm chôm, sầu riêng Ri6.",
        "notes": "Bạn nên mặc trang phục thoải mái, mang theo nón nhen."
    },
    "Khu du lịch Cồn Phụng & Di tích Đạo Dừa": {
        "dest_name": "Khu du lịch Cồn Phụng & Di tích Đạo Dừa",
        "province": "Tỉnh Vĩnh Long",
        "source": "https://bentretourism.vn/",
        "canonical_answer": "Khu du lịch Cồn Phụng tọa lạc trên sông Tiền thuộc ấp 10, xã Tân Thạch, huyện Châu Thành, tỉnh Bến Tre. Điểm nhấn tại Cồn Phụng là quần thể di tích Đạo Dừa do ông Nguyễn Thành Nam sáng lập với tháp Cửu Trùng Đài và 9 trụ cột chạm rồng uy nghi. Giá vé vào cổng Cồn Phụng là 50.000đ/người lớn, có dịch vụ chèo xuồng ba lá trong rạch dừa nước và xem nghệ nhân nấu kẹo dừa thủ công.",
        "address": "Ấp 10, xã Tân Thạch, huyện Châu Thành, tỉnh Bến Tre (cụm Vĩnh Long)",
        "time_hours": "Mở cửa từ 7h00 - 17h30 hàng ngày.",
        "ticket_price": "Vé vào cổng KDL: 50.000đ/người lớn, 30.000đ/trẻ em.",
        "highlights": "Khám phá di tích Đạo Dừa chín con rồng độc đáo, câu cá sấu giải trí, xem quy trình nấu kẹo dừa thủ công.",
        "transport": "Đi thuyền từ bến tàu du lịch Mỹ Tho hoặc phà Rạch Miễu sang cù lao.",
        "specialties": "Kẹo dừa Bến Tre, củ hủ dừa xào tép, gà nướng lu.",
        "notes": "Bạn nên mặc trang phục thoải mái, mang theo nón nhen."
    },
    "Làng hoa cảnh Chợ Lách & Vườn cây ăn trái Cái Mơn": {
        "dest_name": "Làng hoa cảnh Chợ Lách & Vườn cây ăn trái Cái Mơn",
        "province": "Tỉnh Vĩnh Long",
        "source": "https://bentretourism.vn/",
        "canonical_answer": "Vùng Chợ Lách - Cái Mơn (thuộc xã Vĩnh Thành và thị trấn Chợ Lách, huyện Chợ Lách, tỉnh Bến Tre) là thủ phủ cây giống, hoa kiểng và trái cây đặc sản lớn bậc nhất Nam Bộ. Nơi đây nổi tiếng với sầu riêng Cái Mơn hạt lép, chôm chôm nhãn, bòn bon và các loại cây kiểng bonsai tạo hình nghệ thuật. Du khách vào vườn bao bụng ăn trái cây theo mùa với giá vé từ 60.000đ - 100.000đ/người.",
        "address": "Xã Vĩnh Thành & thị trấn Chợ Lách, huyện Chợ Lách, tỉnh Bến Tre (cụm Vĩnh Long)",
        "time_hours": "Mở cửa tự do cả ngày từ 6h30 - 18h00.",
        "ticket_price": "Tham quan miễn phí các vườn hoa và cây kiểng.",
        "highlights": "Khám phá thủ phủ cây giống và hoa kiểng lớn nhất nhì miền Tây, thưởng thức sầu riêng Cái Mơn ngọt béo ngậy.",
        "transport": "Theo Quốc lộ 57 qua cầu Cổ Chiên về Chợ Lách.",
        "specialties": "Sầu riêng Cái Mơn, măng cụt, chôm chôm nhãn.",
        "notes": "Bạn nên mặc trang phục thoải mái, mang theo nón nhen."
    },
    "Quần thể Ao Bà Om & Chùa Âng (Chùa Ângkorajaborey)": {
        "dest_name": "Quần thể Ao Bà Om & Chùa Âng (Chùa Ângkorajaborey)",
        "province": "Tỉnh Vĩnh Long",
        "source": "http://dulichtravinh.com.vn/",
        "canonical_answer": "Di tích lịch sử - danh lam thắng cảnh quốc gia Ao Bà Om và Chùa Âng tọa lạc tại khóm 4, Phường 8, TP. Trà Vinh, tỉnh Trà Vinh. Ao Bà Om là hồ nước ngọt phẳng lặng bao bọc bởi hàng trăm cây dầu, sao cổ thụ có bộ rễ trồi kỳ thú. Liền kề ao là Chùa Âng - ngôi chùa Khmer cổ kính bậc nhất Trà Vinh xây dựng từ thế kỷ thứ 10 theo kiến trúc Angkor uy nghiêm. Khu danh thắng mở cửa tự do 24/7.",
        "address": "Khóm 4, Phường 8, TP. Trà Vinh, tỉnh Trà Vinh (cụm Vĩnh Long)",
        "time_hours": "Ao mở cửa tự do 24/24. Chùa Âng đón khách từ 6h00 - 18h00.",
        "ticket_price": "Hoàn toàn miễn phí vé vào cổng tham quan.",
        "highlights": "Dạo mát quanh ao nước cổ kính rợp bóng cây sao cổ thụ có bộ rễ trồi kỳ thú, chiêm bái Chùa Âng cổ nhất tỉnh.",
        "transport": "Cách trung tâm TP. Trà Vinh khoảng 5km theo Quốc lộ 53.",
        "specialties": "Bún nước lèo Trà Vinh, bún suông, bánh tét Trà Cuôn.",
        "notes": "Bạn nên mặc trang phục thoải mái, mang theo nón nhen."
    },
    "Văn Thánh Miếu Vĩnh Long": {
        "dest_name": "Văn Thánh Miếu Vĩnh Long",
        "province": "Tỉnh Vĩnh Long",
        "source": "https://vinhlongtourist.vn/vi/home",
        "canonical_answer": "Di tích lịch sử văn hóa quốc gia Văn Thánh Miếu Vĩnh Long tọa lạc tại đường Trần Phú, Phường 4, TP. Vĩnh Long, tỉnh Vĩnh Long. Đây là một trong ba Văn Miếu Nho học đầu tiên được xây dựng tại Nam Bộ (năm 1864) do Kinh lược sứ Phan Thanh Giản và Đốc học Nguyễn Thông chỉ đạo. Khuôn viên rợp bóng cổ thụ, có Văn Xương Các và điện Đại Thành, mở cửa miễn phí cho du khách và học sinh đến dâng hương tưởng niệm.",
        "address": "Đường Trần Phú, Phường 4, TP. Vĩnh Long, tỉnh Vĩnh Long",
        "time_hours": "Mở cửa đón khách từ 7h00 - 17h00 hàng ngày.",
        "ticket_price": "Miễn phí vé vào cổng.",
        "highlights": "Thăm một trong ba Văn Miếu Nho học đầu tiên của Nam Bộ xây từ năm 1864, tưởng niệm danh sĩ Phan Thanh Giản.",
        "transport": "Tọa lạc ngay đường Trần Phú, trung tâm TP. Vĩnh Long.",
        "specialties": "Khoai lang Bình Tân, bánh tráng nem cù lao Lục Sĩ.",
        "notes": "Bạn nên mặc trang phục thoải mái, mang theo nón nhen."
    },
    "Đặc sản Dừa sáp Cầu Kè & Bún nước lèo Trà Vinh": {
        "dest_name": "Đặc sản Dừa sáp Cầu Kè & Bún nước lèo Trà Vinh",
        "province": "Tỉnh Vĩnh Long",
        "source": "http://dulichtravinh.com.vn/",
        "canonical_answer": "Dừa sáp Cầu Kè là loại dừa đặc sản đặc hữu quý hiếm duy nhất chỉ có tại vùng đất giồng cát huyện Cầu Kè, tỉnh Trà Vinh. Dừa có cơm dày mềm xốp như kem, nước dừa đặc sánh béo ngậy. Giá một trái dao động từ 120.000đ - 200.000đ/trái. Ngoài ra, ẩm thực Trà Vinh còn nổi tiếng với tô Bún nước lèo chuẩn vị nấu từ mắm bò hóc và món Chù ụ rang me vùng duyên hải Ba Động.",
        "address": "Huyện Cầu Kè & TP. Trà Vinh, tỉnh Trà Vinh (cụm Vĩnh Long)",
        "time_hours": "Các quán mở bán từ 7h00 - 21h00 hàng ngày.",
        "ticket_price": "Dừa sáp từ 120.000đ - 200.000đ/trái. Bún nước lèo từ 35.000đ - 45.000đ/tô.",
        "highlights": "Thưởng thức dừa sáp đặc hữu duy nhất với cơm dẻo quánh béo ngậy như kem, ăn bún suông tôm đất chuẩn vị.",
        "transport": "Cầu Kè cách TP. Trà Vinh khoảng 40km.",
        "specialties": "Dừa sáp dầm sữa đá, bún suông, bún nước lèo, chù ụ rang me.",
        "notes": "Bạn nên mặc trang phục thoải mái, mang theo nón nhen."
    },
    "Làng nổi Tân Lập": {
        "dest_name": "Làng nổi Tân Lập",
        "province": "Tỉnh Đồng Tháp",
        "source": "https://dulichlongan.gov.vn/",
        "canonical_answer": "Khu du lịch sinh thái Làng nổi Tân Lập tọa lạc trên Quốc lộ 62 thuộc xã Tân Lập, huyện Mộc Hóa, tỉnh Long An (tiểu vùng sinh thái Đồng Tháp Mười). Điểm nhấn tại đây là con đường bê tông uốn lượn xuyên qua rừng tràm nguyên sinh dài 5km và đài quan sát cao 38m phóng tầm mắt trọn vẹn cảnh sắc Đồng Tháp Mười. Giá vé vào cổng: 70.000đ/người lớn (ngày thường) và 80.000đ/người (cuối tuần, lễ tết). Phí xuồng chèo hoặc tắc ráng 50.000đ - 60.000đ/khách.",
        "address": "Quốc lộ 62, xã Tân Lập, huyện Mộc Hóa, tỉnh Long An (cụm Đồng Tháp)",
        "time_hours": "Mở cửa từ 7h30 - 17h30 hàng ngày.",
        "ticket_price": "Vé cổng: 70.000đ - 80.000đ/người. Xuồng chèo/tắc ráng: 50.000đ - 60.000đ/người.",
        "highlights": "Đi bộ trên con đường xuyên rừng tràm dài 5km chụp ảnh sống ảo siêu đẹp, leo tháp canh 38m ngắm rừng xanh ngát.",
        "transport": "Cách TP.HCM khoảng 100km theo tuyến Quốc lộ 62 hướng Mộc Hóa.",
        "specialties": "Cá lóc nướng trui, lẩu cá linh bông điên điển, bánh xèo miền Tây.",
        "notes": "Bạn nên mặc trang phục thoải mái, mang theo nón nhen."
    },
    "Vườn thú Mỹ Quỳnh Safari (Đức Hòa)": {
        "dest_name": "Vườn thú Mỹ Quỳnh Safari (Đức Hòa)",
        "province": "Tỉnh Đồng Tháp",
        "source": "https://dulichlongan.gov.vn/",
        "canonical_answer": "Vườn thú Mỹ Quỳnh Safari tọa lạc tại ấp Bàu Công, xã Tân Mỹ, huyện Đức Hòa, tỉnh Long An (vị trí cửa ngõ giáp ranh giữa TP.HCM và Long An), cách trung tâm Sài Gòn khoảng 40 - 45 km. Đây là công viên động vật bán hoang dã lớn nhất miền Tây với trải nghiệm ngồi xe bus chuyên dụng ngắm hổ, sư tử, hươu cao cổ ở cự ly gần. Tuyến đường nhanh nhất: Từ TP.HCM đi theo QL22 đến ngã tư cầu vượt Củ Chi rẽ trái vào Tỉnh lộ 8 (ĐT8) qua cầu Thầy Cai, sau đó rẽ vào đường Bàu Công 1.5km là tới.",
        "address": "Ấp Bàu Công, xã Tân Mỹ, huyện Đức Hòa, tỉnh Long An (cụm Đồng Tháp)",
        "time_hours": "Mở cửa từ 8h00 - 18h00 hàng ngày (ngưng bán vé sau 16h30).",
        "ticket_price": "Vé vườn thú mở: 100k/người lớn, 60k/trẻ em. Vé trọn gói Safari xe bus: 200k/người lớn, 140k/trẻ em.",
        "highlights": "Công viên động vật bán hoang dã lớn nhất miền Tây, ngồi xe bus ngắm hổ, sư tử, hươu cao cổ ngay cự ly gần.",
        "transport": "Cách Sài Gòn chỉ 40-45km qua QL22 ngã tư Củ Chi rẽ ĐT8 vào đường Bàu Công.",
        "specialties": "Bò tơ Củ Chi, bún đậu, các món ăn dân dã miệt vườn.",
        "notes": "Bạn nên mặc trang phục thoải mái, mang theo nón nhen."
    },
    "Khu bảo tồn Dược liệu Đồng Tháp Mười (Cánh đồng bất tận)": {
        "dest_name": "Khu bảo tồn Dược liệu Đồng Tháp Mười (Cánh đồng bất tận)",
        "province": "Tỉnh Đồng Tháp",
        "source": "https://dulichlongan.gov.vn/",
        "canonical_answer": "Khu bảo tồn Đa dạng sinh học và Nghiên cứu Phát triển Dược liệu Đồng Tháp Mười (KDL Cánh đồng bất tận) tọa lạc tại khu phố 3, thị trấn Bình Phong Thạnh, huyện Mộc Hóa, tỉnh Long An. Nơi đây từng là bối cảnh chính của bộ phim điện ảnh 'Cánh đồng bất tận' chuyển thể từ tác phẩm của nhà văn Nguyễn Ngọc Tư. Du khách trải nghiệm chèo thuyền kayak trên kênh nước đỏ dược liệu, tắm tinh dầu tràm gió nguyên chất, đạp xe giữa rừng tràm và thưởng thức thực dưỡng thảo dược.",
        "address": "Khu phố 3, thị trấn Bình Phong Thạnh, huyện Mộc Hóa, tỉnh Long An (cụm Đồng Tháp)",
        "time_hours": "Mở cửa đón khách từ 7h30 - 17h00 hàng ngày.",
        "ticket_price": "Tour trải nghiệm và tắm rừng dược liệu: từ 200.000đ - 350.000đ/người.",
        "highlights": "Chiêm ngưỡng cánh đồng rừng tràm gió bất tận (từng là bối cảnh phim điện ảnh), trải nghiệm tắm rừng tinh dầu thư thái.",
        "transport": "Cách TP.HCM khoảng 90km theo trục Quốc lộ 62.",
        "specialties": "Trà hoa sen, cá đồng nướng mọi, lẩu gà lá giang.",
        "notes": "Bạn nên mặc trang phục thoải mái, mang theo nón nhen."
    },
    "Nhà cổ Trăm Cột Cần Đước & Làng nghề làm trống Bình An": {
        "dest_name": "Nhà cổ Trăm Cột Cần Đước & Làng nghề làm trống Bình An",
        "province": "Tỉnh Đồng Tháp",
        "source": "https://dulichlongan.gov.vn/",
        "canonical_answer": "Di tích lịch sử - kiến trúc nghệ thuật quốc gia Nhà cổ Trăm Cột tọa lạc tại ấp Cầu Ngang, xã Long Hựu Đông, huyện Cần Đước, tỉnh Long An. Ngôi nhà rường Huế cổ kính xây dựng năm 1898 gồm đúng 120 cột (trong đó 68 cột chính) bằng gỗ quý căm xe, gõ đỏ chạm trổ hoa văn tinh xảo độc nhất Nam Bộ, mở cửa tham quan miễn phí. Cùng tuyến du lịch là Làng nghề làm trống Bình An truyền thống trăm năm tuổi tại xã Bình An, huyện Thủ Thừa, tỉnh Long An.",
        "address": "Ấp Cầu Ngang, xã Long Hựu Đông, huyện Cần Đước & xã Bình An, huyện Thủ Thừa, tỉnh Long An (cụm Đồng Tháp)",
        "time_hours": "Mở cửa từ 7h30 - 17h00 hàng ngày.",
        "ticket_price": "Miễn phí vé tham quan.",
        "highlights": "Chiêm ngưỡng ngôi nhà cổ 120 cột kiến trúc cung đình Huế độc nhất vô nhị ở Nam Bộ và làng trống da trâu trăm năm.",
        "transport": "Cách TP.HCM khoảng 40km theo tuyến Quốc lộ 50 về Cần Đước.",
        "specialties": "Gạo nàng thơm Chợ Đào, lạp xưởng tươi Cần Đước.",
        "notes": "Bạn nên mặc trang phục thoải mái, mang theo nón nhen."
    },
}

# Cơ sở tri thức theo 5 Cụm Tỉnh/Thành phố lớn vùng ĐBSCL
PROVINCES_DATA = {
    "cần thơ": {
        "name": "Thành phố Cần Thơ",
        "full_name": "Thành phố Cần Thơ (mới, gồm Cần Thơ, Hậu Giang, Sóc Trăng)",
        "source": "https://canthotourism.vn/ | https://soctrangtourism.vn/ | https://dulichhaugiang.com.vn/",
        "aliases": ["cần thơ", "can tho", "thành phố cần thơ", "thanh pho can tho", "tp cần thơ", "tp can tho", "tây đô", "tay do", "hậu giang", "hau giang", "sóc trăng", "soc trang", "ninh kiều", "bình thủy", "cái răng", "phụng hiệp", "long mỹ", "ngã bảy", "mỹ xuyên", "vũng thơm"],
        "destinations": ["Chợ nổi Cái Răng", "Bến Ninh Kiều & Cầu đi bộ Tình Yêu", "Cồn Sơn sinh thái", "Nhà cổ Bình Thủy", "Khu bảo tồn thiên nhiên Lung Ngọc Hoàng", "Chợ nổi Ngã Bảy (Phụng Hiệp)", "Khu văn hóa lịch sử Long Mỹ", "Chùa Dơi (Chùa Mahatup)", "Chùa Chén Kiểu (Chùa Sà Lôn)", "Lễ hội Oóc Om Bóc & Đua ghe Ngo", "Bánh pía Sóc Trăng & Bún nước lèo"],
        "all_info": "Dạ chào bạn nhen! Nếu bạn đang lên kế hoạch du lịch Cần Thơ thì đất Tây Đô gạo trắng nước trong luôn sẵn lòng đón bạn nè. Sau đợt sáp nhập mở rộng, Cần Thơ hiện nay bao gồm cả khu vực Hậu Giang và Sóc Trăng, tạo nên một vùng đất cực kỳ trù phú với đủ các trải nghiệm từ chợ nổi sông nước, cù lao xanh miệt vườn, rừng tràm ngập nước đến những ngôi chùa Khmer trăm năm tuổi.\n\nMình gửi bạn trọn bộ tất cả các điểm đến và kinh nghiệm vui chơi hay nhất ở Cần Thơ để bạn dễ lên lịch trình nhé:\n\n### 🏛️ Các điểm tham quan, vui chơi nổi bật nhất bạn nên ghé:\n\n1. **Chợ nổi Cái Răng (ngay trung tâm Cần Thơ):**\nĐặc trưng số một của miền Tây sông nước, chợ họp nhộn nhịp từ 5h00 đến 7h30 sáng hàng ngày. Bạn nên đi đò từ bến Ninh Kiều ra đón bình minh, ngắm 'cây bẹo' và nhớ thưởng thức tô bún riêu, hủ tiếu nổi nóng hổi ngay trên ghe nhen (vé ghép đoàn tầm 80k - 100k/người, thuê tàu riêng khoảng 350k - 500k/chuyến).\n\n2. **Bến Ninh Kiều & Cầu đi bộ Tình Yêu (quận Ninh Kiều):**\nBiểu tượng thơ mộng của Cần Thơ, mở cửa tự do 24/24. Buổi tối ra cầu đi bộ ngắm phố lên đèn gió sông mát rượi, hoặc lên du thuyền ẩm thực sông Hậu ăn tối nghe đờn ca tài tử từ 19h00 - 21h00 (món ăn gọi theo thực đơn từ 150k - 350k/người).\n\n3. **Cồn Sơn sinh thái (quận Bình Thủy):**\nCù lao xanh trên sông Hậu, qua đò Cô Bắc chỉ mất 5-7 phút (10k - 15k/lượt). Qua cồn bạn sẽ được mát-xa cá koi ở bè cá Bảy Bon, xem biểu diễn 'cá lóc bay' độc nhất vô nhị và tự tay nhào bột làm bánh dân gian Nam Bộ (vé trải nghiệm từng điểm khoảng 40k - 50k).\n\n4. **Nhà cổ Bình Thủy (144 Bùi Hữu Nghĩa):**\nDinh thự cổ 5 gian 2 mái xây từ năm 1870 của gia tộc họ Dương, kiến trúc Đông - Tây tuyệt đẹp từng quay bộ phim nổi tiếng 'Người Tình' (L'Amant). Mở cửa hàng ngày 7h30 - 12h00 và 14h00 - 18h00, vé vào cổng 30k/người.\n\n5. **Khu bảo tồn thiên nhiên Lung Ngọc Hoàng (khu vực Hậu Giang):**\nĐược ví như 'lá phổi xanh' của toàn vùng ĐBSCL. Bạn sẽ được ngồi xuồng máy len lỏi giữa rừng tràm ngập nước nguyên sinh ngắm hàng trăm loài chim trời sải cánh (vé trọn gói tham quan và đi xuồng khoảng 100k - 120k/khách).\n\n6. **Chợ nổi Ngã Bảy Phụng Hiệp (khu vực Hậu Giang):**\nNơi giao thoa huyền thoại của 7 nhánh kênh sông, gắn liền bài vọng cổ 'Tình anh bán chiếu'. Đến đây bạn có thể thăm làng nghề đan cần xé tre và thưởng thức cam sành múi đỏ ngọt lịm.\n\n7. **Khu di tích lịch sử Long Mỹ (Chiến thắng Chương Thiện):**\nDi tích quốc gia đặc biệt ghi dấu chiến công đánh bại 75 lượt tiểu đoàn địch của quân và dân miền Tây, khuôn viên rộng lớn uy nghiêm mở cửa đón khách miễn phí.\n\n8. **Chùa Dơi - Chùa Mahatup (khu vực Sóc Trăng):**\nNgôi chùa Khmer cổ kính bậc nhất Nam Bộ với kiến trúc Angkor rực rỡ, khuôn viên rợp bóng cây cổ thụ là nơi cư ngụ tự nhiên của hàng nghìn chú dơi ngựa quạ khổng lồ (vào cửa tự do, trang phục lịch sự).\n\n9. **Chùa Chén Kiểu - Chùa Sà Lôn (Mỹ Xuyên, Sóc Trăng):**\nNgôi chùa độc đáo ốp trang trí tỉ mỉ bằng hàng triệu mảnh chén đĩa kiểu gốm sứ tinh xảo, nơi lưu giữ bộ bàn ghế quý của Công tử Bạc Liêu từng hiến tặng (mở cửa miễn phí).\n\n10. **Lễ hội Oóc Om Bóc & Đua ghe Ngo (dòng sông Maspéro):**\nLễ hội truyền thống lớn nhất năm của đồng bào Khmer vào rằm tháng 10 Âm lịch, xem các đội chùa tranh tài đua ghe Ngo rực lửa dọc hai bên bờ sông Maspéro.\n\n11. **Ẩm thực đặc sản:**\nNhớ đừng bỏ lỡ Bánh pía sầu riêng trứng muối Vũng Thơm (các lò danh tiếng như Tân Huê Viên, Tân Huê Lợi trên QL1A) và tô Bún nước lèo Sóc Trăng cá lóc đồng đậm đà thơm ngát mùi ngải bún.\n\n---\n\n### 🕒 Thời điểm du lịch lý tưởng:\nCần Thơ đi mùa nào cũng có cái hay riêng. Thích ăn trái cây thì đi từ tháng 5 đến tháng 8; thích ngắm mùa nước nổi và xem đua ghe Ngo thì đi tháng 9 đến tháng 11 Âm lịch; hoặc đi giáp Tết để ngắm sắc hoa rực rỡ.\n\n### 🎟️ Chi phí dự kiến:\nNhiều điểm mở cửa hoàn toàn tự do (Bến Ninh Kiều, Chùa Dơi, Chùa Chén Kiểu, Di tích Long Mỹ). Các điểm tham quan khác chi phí rất bình dân: Nhà cổ Bình Thủy (30k), Cồn Sơn (đò 10k-15k, vé vườn 40k-50k), Lung Ngọc Hoàng (100k-120k), thuê tàu Chợ nổi Cái Răng (80k-100k vé ghép hoặc 350k-500k tàu riêng).\n\n🔗 **Cổng thông tin du lịch chính thức:** [canthotourism.vn](https://canthotourism.vn/) hoặc [soctrangtourism.vn](https://soctrangtourism.vn/).\n\nBạn đang ưng ý điểm nào nhất trong mấy chỗ trên, hay muốn mình mách nước chi tiết hơn về giờ giấc, giá vé hay chỗ ăn chơi ở điểm nào thì cứ nhắn mình nghen!"
    },
    "an giang": {
        "name": "Tỉnh An Giang",
        "full_name": "Tỉnh An Giang (mới, gồm An Giang & Kiên Giang)",
        "source": "https://angiang.gov.vn/vi/du-lich | https://dulichkiengiang.gov.vn/",
        "aliases": ["an giang", "kiên giang", "kien giang", "phú quốc", "phu quoc", "hà tiên", "ha tien", "châu đốc", "chau doc", "bảy núi", "bay nui", "tịnh biên", "tri tôn", "nam du", "bà lụa"],
        "destinations": ["Rừng tràm Trà Sư", "Miếu Bà Chúa Xứ Núi Sam & Cáp treo Núi Sam", "Thành phố đảo Phú Quốc", "Quần đảo Nam Du & Quần đảo Bà Lụa", "Thành phố Hà Tiên thập cảnh", "Vùng Bảy Núi Thất Sơn & Hồ Tà Pạ"],
        "all_info": "Dạ chào bạn! Về An Giang (mới, gồm cả An Giang và Kiên Giang) thì đây là vùng đất du lịch cực kỳ phong phú, kết hợp giữa du lịch tâm linh, văn hóa Bảy Núi Thất Sơn huyền bí và thiên đường biển đảo Phú Quốc, Nam Du.\n\nMình tổng hợp các điểm tham quan nổi tiếng nhất tại An Giang để bạn tham khảo nhé:\n\n### 🏛️ Các điểm đến không thể bỏ qua:\n1. **Rừng tràm Trà Sư (Tịnh Biên):** Bạt ngàn bèo cám xanh mướt, đi xuồng chèo và tắc ráng ngắm chim trời rợp bóng cây tràm, check-in cầu tre vạn bước xuyên rừng (vé trọn gói tầm 150k - 200k/người).\n2. **Miếu Bà Chúa Xứ Núi Sam & Cáp treo Núi Sam (Châu Đốc):** Trung tâm hành hương tâm linh lớn nhất Nam Bộ (vào miếu miễn phí; vé cáp treo lên đỉnh núi 150k/khứ hồi).\n3. **Thành phố đảo Phú Quốc (Đảo ngọc):** Thiên đường biển đảo quốc tế với Bãi Sao, Bãi Khem cát trắng mịn; Cáp treo Hòn Thơm 3 dây dài nhất thế giới (650k - 700k/vé) và thành phố không ngủ Grand World mở cửa 24/7.\n4. **Quần đảo Nam Du & Quần đảo Bà Lụa (Kiên Hải):** Biển đảo hoang sơ tuyệt đẹp, nước biển xanh màu ngọc bích tại Bãi Cây Mến (tàu cao tốc từ Rạch Giá ra đảo khoảng 250k - 290k/lượt).\n5. **Thành phố Hà Tiên thập cảnh (Hà Tiên):** Khám phá Thạch Động gắn với truyền thuyết Thạch Sanh (vé 20k), viếng Lăng Mạc Cửu và tắm biển Mũi Nai.\n6. **Vùng Bảy Núi Thất Sơn & Hồ Tà Pạ (Tri Tôn):** 'Tuyệt Tình Cốc' hồ nước trong vắt trên vách đá, Chùa Khmer Tà Pạ trên núi cao và món gà đốt lá chúc Ô Thum trứ danh.\n\n---\n### 🕒 Thời điểm đi đẹp nhất:\nMùa nước nổi (tháng 9 - 11) thích hợp đi Trà Sư; mùa biển êm (tháng 11 đến tháng 4) tuyệt nhất để đi Phú Quốc, Nam Du; Lễ hội Vía Bà Chúa Xứ vào tháng 4 Âm lịch.\n\nBạn muốn tìm hiểu chi tiết hơn về điểm nào trong các điểm trên thì cứ nhắn mình nhé!"
    },
    "cà mau": {
        "name": "Tỉnh Cà Mau",
        "full_name": "Tỉnh Cà Mau (mới, gồm Cà Mau & Bạc Liêu)",
        "source": "https://dulichcamau.info/ | https://dulichbaclieu.gov.vn/",
        "aliases": ["cà mau", "ca mau", "bạc liêu", "bac lieu", "đất mũi", "dat mui", "năm căn", "nam can", "u minh hạ", "u minh ha", "tắc sậy", "giá rai"],
        "destinations": ["Khu du lịch Quốc gia Mũi Cà Mau & Cột mốc Tọa độ GPS 0001", "Vườn quốc gia U Minh Hạ", "Cánh đồng Điện gió Bạc Liêu (Nhà máy điện gió ven biển)", "Nhà Công tử Bạc Liêu & Quảng trường Hùng Vương", "Nhà thờ Tắc Sậy (Cha Diệp) & Mộ Cha Trương Bửu Diệp", "Cua Cà Mau Năm Căn"],
        "all_info": "Dạ chào bạn! Đến với Cà Mau (mới, gồm Cà Mau và Bạc Liêu) là bạn đang về với vùng đất địa đầu cực Nam Tổ quốc, nơi phù sa lấn biển quanh năm và gắn liền với những giai thoại thú vị về Công tử Bạc Liêu.\n\nMình tổng hợp nhanh các điểm đến nổi tiếng nhất ở Cà Mau cho bạn nè:\n\n### 🏛️ Các điểm tham quan tiêu biểu:\n1. **Khu du lịch Quốc gia Mũi Cà Mau & Cột mốc GPS 0001 (Đất Mũi):** Điểm cực Nam của đất nước, nơi ngắm cả mặt trời mọc và lặn trên biển, check-in Cột cờ Hà Nội tại Đất Mũi và đi cano xuyên rừng đước bãi bồi (vé vào cổng 30k/người).\n2. **Vườn quốc gia U Minh Hạ (huyện U Minh):** Rừng tràm than bùn nguyên sinh, trải nghiệm theo chân thợ rừng đi gác kèo ong, câu cá đồng (vé cổng 20k - 30k).\n3. **Cánh đồng Điện gió Bạc Liêu:** Cung đường cầu dẫn ra biển ngắm hàng chục cánh quạt gió khổng lồ, chụp ảnh bình minh hoặc hoàng hôn siêu đẹp (vé 30k - 40k).\n4. **Nhà Công tử Bạc Liêu:** Dinh thự cổ phong cách Pháp tráng lệ thời thuộc địa, nghe kể chuyện Công tử đốt tiền nấu trứng vang bóng một thời (vé 30k).\n5. **Nhà thờ Tắc Sậy - Mộ Cha Trương Bửu Diệp (thị xã Giá Rai):** Trung tâm hành hương Công giáo nổi tiếng linh thiêng (mở cửa 24/24, miễn phí vé).\n6. **Thưởng thức Cua biển Cà Mau Năm Căn:** Cua thịt, cua gạch tươi sống ngon ngọt số 1 miền Tây.\n\nBạn muốn biết thêm chi tiết về đường đi, giá vé hay chỗ ăn uống ở điểm nào thì cứ hỏi mình nhen!"
    },
    "đồng tháp": {
        "name": "Tỉnh Đồng Tháp",
        "full_name": "Tỉnh Đồng Tháp (mới, gồm Đồng Tháp & Tiền Giang; liên kết tiểu vùng Đồng Tháp Mười)",
        "source": "https://dongthap.gov.vn/ | https://www.dulichtiengiang.com.vn/ | https://dulichlongan.gov.vn/",
        "aliases": ["đồng tháp", "dong thap", "tiền giang", "tien giang", "long an", "sa đéc", "sa dec", "tam nông", "tam nong", "mỹ tho", "my tho", "cái bè", "cai be", "thới sơn", "tân lập", "tan lap", "đồng tháp mười", "mỹ quỳnh", "cần đước", "đức hòa", "mộc hóa", "cánh đồng bất tận"],
        "destinations": [
            "Làng hoa kiểng Sa Đéc",
            "Vườn quốc gia Tràm Chim (Tam Nông)",
            "Khu di tích lịch sử Xẻo Quýt",
            "Chợ nổi Cái Bè & Chùa Vĩnh Tràng",
            "Cù lao Thới Sơn (Cồn Lân)",
            "Trại rắn Đồng Tâm",
            "Làng nổi Tân Lập",
            "Vườn thú Mỹ Quỳnh Safari (Đức Hòa)",
            "Khu bảo tồn Dược liệu Đồng Tháp Mười (Cánh đồng bất tận)",
            "Nhà cổ Trăm Cột Cần Đước & Làng nghề làm trống Bình An"
        ],
        "all_info": "Dạ chào bạn! Du lịch Đồng Tháp (mới, gồm Đồng Tháp và Tiền Giang; kết nối tiểu vùng sinh thái Đồng Tháp Mười với khu vực Long An cũ) nổi tiếng với xứ sở Sen Hồng thanh bình, làng hoa Sa Đéc bốn mùa rực rỡ và miệt vườn sông nước sông Tiền.\n\nDưới đây là các điểm tham quan nổi tiếng nhất bạn nên ghé:\n\n### 🏛️ Các điểm đến nổi bật:\n1. **Làng hoa kiểng Sa Đéc (Sa Đéc):** Thủ phủ hoa kiểng lớn nhất miền Tây với hàng trăm vườn hoa trồng trên giàn tre ngập nước (mở cửa tự do từ 6h00 - 18h00, rực rỡ nhất giáp Tết).\n2. **Vườn quốc gia Tràm Chim (Tam Nông):** Khu Ramsar ngập nước thế giới, nơi lưu trú của sếu đầu đỏ quý hiếm, chèo xuồng ngắm hoa sen, hoa súng bạt ngàn (vé cổng 20k, xuồng tắc ráng 500k - 800k).\n3. **Khu di tích lịch sử Xẻo Quýt (Cao Lãnh):** Căn cứ kháng chiến giữa rừng tràm nguyên sinh râm mát (vé cổng 20k, xuồng ba lá 20k).\n4. **Chợ nổi Cái Bè & Chùa Vĩnh Tràng (khu vực Tiền Giang):** Kiến trúc cổ kính giao thoa Á - Âu lộng lẫy và nét văn hóa chợ nổi ngã ba sông Tiền.\n5. **Cù lao Thới Sơn - Cồn Lân (Mỹ Tho):** Đi xuồng ba lá dưới rặng dừa nước, uống trà mật ong hoa nhãn, nghe đờn ca tài tử (tour trọn gói 100k - 150k).\n6. **Trại rắn Đồng Tâm (Châu Thành):** Bảo tàng rắn lớn nhất Việt Nam với hơn 50 loài (vé người lớn 50k, trẻ em 30k).\n7. **Làng nổi Tân Lập (liên kết tiểu vùng Đồng Tháp Mười - Long An cũ):** Con đường đi bộ xuyên rừng tràm dài 5km và tháp canh 38m ngắm toàn cảnh Đồng Tháp Mười (vé cổng 70k - 80k).\n8. **Vườn thú Mỹ Quỳnh Safari (liên kết Đức Hòa - Long An cũ):** Công viên động vật bán hoang dã với trải nghiệm xe bus ngắm thú (vé 100k - 200k).\n9. **KBT Dược liệu Cánh đồng bất tận (liên kết Mộc Hóa - Long An cũ):** Trải nghiệm tắm rừng tinh dầu tràm gió nguyên chất giữa bối cảnh phim điện ảnh nổi tiếng (tour 200k - 350k).\n10. **Nhà cổ Trăm Cột Cần Đước (liên kết Long An cũ):** Kiệt tác nhà rường cổ 120 cột gỗ quý thời Nguyễn độc nhất Nam Bộ (miễn phí).\n\nBạn đang tính đi điểm nào ở Đồng Tháp, cần mình chia sẻ thêm kinh nghiệm cứ nhắn mình nhé!"
    },
    "vĩnh long": {
        "name": "Tỉnh Vĩnh Long",
        "full_name": "Tỉnh Vĩnh Long (mới, gồm Vĩnh Long, Bến Tre, Trà Vinh)",
        "source": "https://vinhlongtourist.vn/vi/home | https://bentretourism.vn/ | http://dulichtravinh.com.vn/",
        "aliases": ["vĩnh long", "vinh long", "bến tre", "ben tre", "trà vinh", "tra vinh", "cù lao an bình", "mang thít", "cồn phụng", "chợ lách", "cái mơn", "ao bà om", "cầu kè"],
        "destinations": ["Cù lao An Bình & Làng gốm Mang Thít", "Khu du lịch Cồn Phụng & Di tích Đạo Dừa", "Làng hoa cảnh Chợ Lách & Vườn cây ăn trái Cái Mơn", "Quần thể Ao Bà Om & Chùa Âng (Chùa Ângkorajaborey)", "Văn Thánh Miếu Vĩnh Long", "Đặc sản Dừa sáp Cầu Kè & Bún nước lèo Trà Vinh"],
        "all_info": "Dạ chào bạn! Tỉnh Vĩnh Long (mới, bao gồm cả Vĩnh Long, Bến Tre và Trà Vinh) là trái tim miệt vườn của ba dải cù lao trù phú sông Tiền - sông Cổ Chiên, nổi tiếng với vương quốc gốm đỏ Mang Thít, xứ dừa Bến Tre thanh bình và nền văn hóa Khmer độc đáo Trà Vinh.\n\nCác điểm đến đặc sắc nhất bạn nên tham quan gồm có:\n\n### 🏛️ Các điểm đến tiêu biểu:\n1. **Cù lao An Bình & Làng gốm Mang Thít:** Thưởng thức trái cây tại vườn bao bụng (40k - 60k) và check-in 'vương quốc gốm đỏ' với hàng nghìn lò gạch ven sông Cổ Chiên.\n2. **Khu du lịch Cồn Phụng & Di tích Đạo Dừa (Bến Tre):** Khám phá văn hóa xứ dừa, tham quan di tích Đạo Dừa chín con rồng, uống trà mật ong (vé cổng 50k).\n3. **Làng hoa Chợ Lách & Vườn Cái Mơn:** Thủ phủ hoa kiểng, cây giống và trái cây sầu riêng Cái Mơn trứ danh.\n4. **Quần thể Ao Bà Om & Chùa Âng (Trà Vinh):** Ao nước ngọt cổ kính rợp bóng cây cổ thụ trăm năm và ngôi chùa Khmer cổ kính bậc nhất (tham quan tự do).\n5. **Văn Thánh Miếu Vĩnh Long:** Một trong ba Văn Miếu Nho học đầu tiên của Nam Bộ xây dựng năm 1864 (miễn phí).\n6. **Thưởng thức Dừa sáp Cầu Kè & Bún nước lèo Trà Vinh:** Dừa đặc hữu cơm dẻo quánh béo ngậy như kem (120k - 200k/trái) và bún suông đậm đà.\n\nBạn muốn tìm hiểu kỹ hơn về điểm nào thì cứ nói mình nhen!"
    },
}

def format_destination_detail(dest_name: str, specific_intent: Optional[str] = None) -> str:
    """
    Định dạng câu trả lời chi tiết, tự nhiên như hướng dẫn viên du lịch bản địa.
    Không dùng tiêu đề in hoa giật gân, không dùng đường kẻ ngăn cách robot.
    """
    if dest_name not in DESTINATION_FULL_DETAILS:
        return ""

    d = DESTINATION_FULL_DETAILS[dest_name]
    lines = []

    # Lời mở đầu tự nhiên
    lines.append(f"Dạ, về **{d['dest_name']}** ({d['province']}), mình chia sẻ trọn bộ thông tin và kinh nghiệm hữu ích để bạn tham khảo nhen:")
    lines.append("")

    # Nếu người dùng có câu hỏi riêng về Địa chỉ, Giờ giấc, Giá vé, Cách đi
    if specific_intent == "address" and d.get("address"):
        lines.append("### 📍 Vị trí & Địa chỉ hành chính chính thức")
        lines.append(f"• **Điểm đến / Di tích:** {d['dest_name']}")
        lines.append(f"• **Địa chỉ hành chính hiện hành:** {d['address']}")
        lines.append("")
    elif specific_intent == "time_hours" and d.get("time_hours"):
        lines.append("### 🕒 Giờ mở cửa & Khung giờ tham quan đẹp nhất")
        lines.append(d["time_hours"])
        lines.append("")
    elif specific_intent == "ticket_price" and d.get("ticket_price"):
        lines.append("### 🎟️ Giá vé & Chi phí dịch vụ tham khảo")
        lines.append(d["ticket_price"])
        lines.append("*(Lưu ý: Mức giá vé/chi phí dịch vụ mang tính chất tham khảo, có thể thay đổi vào mùa cao điểm du lịch hoặc dịp Lễ, Tết theo quy định niêm yết của Ban Quản lý)*")
        lines.append("")
    elif specific_intent == "transport" and d.get("transport"):
        lines.append("### 🧭 Cách di chuyển & Đường đi thuận tiện")
        lines.append(d["transport"])
        lines.append("")

    # Đôi nét tổng quan (câu trả lời chuẩn chính thống từ 2.000 câu)
    lines.append("### 🏛️ Đôi nét nổi bật & Vị trí hành chính")
    if d.get("address"):
        lines.append(f"📍 **Địa chỉ hành chính hiện hành:** {d['address']}\n")
    lines.append(d["canonical_answer"])
    lines.append("")

    # Thời gian mở cửa (nếu chưa đưa lên đầu)
    if specific_intent != "time_hours" and d.get("time_hours"):
        lines.append("### 🕒 Giờ mở cửa & Khung giờ tham quan đẹp nhất")
        lines.append(d["time_hours"])
        lines.append("")

    # Giá vé (nếu chưa đưa lên đầu)
    if specific_intent != "ticket_price" and d.get("ticket_price"):
        lines.append("### 🎟️ Giá vé & Chi phí dịch vụ")
        lines.append(d["ticket_price"])
        lines.append("*(Lưu ý: Bảng giá dịch vụ và vé tham quan mang tính chất tham khảo, có thể thay đổi theo mùa du lịch hoặc quy định mới nhất của Ban Quản lý)*")
        lines.append("")

    # Trải nghiệm nổi bật
    if d.get("highlights"):
        lines.append("### ✨ Đến đây thì chơi gì, trải nghiệm gì?")
        lines.append(d["highlights"])
        lines.append("")

    # Cách đi lại & lưu ý (nếu chưa đưa lên đầu)
    if specific_intent != "transport" and d.get("transport"):
        lines.append("### 🧭 Cách đi lại & Lưu ý nhỏ")
        lines.append(d["transport"])
        if d.get("notes"):
            lines.append(f"• *Lưu ý:* {d['notes']}")
        lines.append("")

    # Ẩm thực
    if d.get("specialties"):
        lines.append("### 🍜 Món ngon đặc sản gần đây")
        lines.append(d["specialties"])
        lines.append("")

    # Lời kết tự nhiên và nguồn tham khảo
    lines.append(f"🔗 **Cổng du lịch chính thức:** [{d['source']}]({d['source']})")
    lines.append("")
    lines.append("Bạn có cần mình gợi ý thêm chỗ ăn ngon, quán cà phê đẹp hay cách đặt tàu xe gần đây không nè?")

    return "\n".join(lines)


def get_dbscl_overview() -> str:
    """Tổng quan toàn vùng ĐBSCL với lời văn tự nhiên, thân thiện."""
    return """Dạ chào bạn nhen! Đồng bằng sông Cửu Long miền Tây sông nước thì mùa nào cũng đong đầy trải nghiệm thú vị. Sau khi sắp xếp địa giới hành chính, toàn vùng hiện nay gồm 5 cụm tỉnh/thành phố lớn, mỗi nơi mang một nét duyên riêng:

1. **Thành phố Cần Thơ (gồm Cần Thơ, Hậu Giang, Sóc Trăng):** Thủ phủ miền Tây nhộn nhịp với Chợ nổi Cái Răng, Bến Ninh Kiều, Cồn Sơn sinh thái, Nhà cổ Bình Thủy, KBT Lung Ngọc Hoàng, Chùa Dơi, Chùa Chén Kiểu và Lễ hội Đua ghe Ngo rực lửa.
2. **Tỉnh An Giang (gồm An Giang & Kiên Giang):** Vùng đất của văn hóa tâm linh và biển đảo với Rừng tràm Trà Sư, Miếu Bà Chúa Xứ Núi Sam, Đảo Ngọc Phú Quốc, Quần đảo Nam Du hoang sơ và Thất Sơn Bảy Núi.
3. **Tỉnh Cà Mau (gồm Cà Mau & Bạc Liêu):** Về với vùng đất cực Nam Tổ quốc tại Mũi Cà Mau, ngắm rừng tràm U Minh Hạ, Cánh đồng Điện gió ven biển Bạc Liêu, Nhà Công tử Bạc Liêu và thưởng thức cua biển Năm Căn.
4. **Tỉnh Đồng Tháp (gồm Đồng Tháp & Tiền Giang; liên kết tiểu vùng Đồng Tháp Mười):** Vùng đất Sen Hồng thanh bình với Làng hoa Sa Đéc, Khu Ramsar Tràm Chim, Cù lao Thới Sơn, Trại rắn Đồng Tâm cùng các điểm liên kết tiểu vùng Đồng Tháp Mười như Làng nổi Tân Lập, Cánh đồng bất tận.
5. **Tỉnh Vĩnh Long (gồm Vĩnh Long, Bến Tre, Trà Vinh):** Trái tim miệt vườn ba dải cù lao với Cù lao An Bình, Làng gốm Mang Thít, Cồn Phụng Đạo Dừa, Làng hoa Cái Mơn, Ao Bà Om và Chùa Âng.

Bạn đang có dự định đi tỉnh nào hay muốn tìm hiểu chi tiết về điểm đến nào trong số này? Cứ nhắn mình để mình tư vấn cụ thể nhen!"""
