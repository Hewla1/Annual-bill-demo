# -*- coding: utf-8 -*-
import pandas as pd
import pdfplumber
import re
import os
import glob
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')  # 非交互式后端

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'SimHei', 'STHeiti', 'PingFang SC']
plt.rcParams['axes.unicode_minus'] = False

# 定义支出分类规则（尽可能详细的关键词）
CATEGORY_RULES = {
    '餐饮': [
        # 外卖平台
        '餐饮', '美食', '饿了么', '美团', '外卖', '点餐', '订餐',
        # 快餐连锁
        '肯德基', 'KFC', '麦当劳', '必胜客', '汉堡王', '德克士', '华莱士',
        '真功夫', '和府捞面', '老娘舅', '老乡鸡', '乡村基', '大米先生',
        '金拱门', '塔斯汀', '派乐汉堡',
        # 茶饮咖啡
        '奶茶', '咖啡', '茶', '饮品', '蜜雪冰城', '霸王茶姬', '星巴克', '瑞幸', 'luckin',
        '喜茶', 'HEYTEA', '奈雪', '茶百道', '古茗', 'CoCo', '一点点', '书亦烧仙草',
        '益禾堂', '沪上阿姨', '茶颜悦色', '甜啦啦', '幸运咖', 'Manner',
        # 餐厅类型
        '火锅', '烧烤', '羊肉串', '汉堡', '面馆', '餐厅', '食堂', '小吃',
        '川菜', '湘菜', '粤菜', '东北菜', '西餐', '日料', '韩餐', '烤肉',
        '串串', '麻辣烫', '冒菜', '米线', '米粉', '拉面', '刀削面', '重庆小面',
        # 具体商家
        '外婆家', '泉膳', '清衣舍', '师生驿站', '一卡通',
        'TACOSTAR', '塔可星', '风入松饮品', '吴云小吃', '厨八艺',
        '胖哥俩', '小禾山', 'Willwill', '自由餐吧', '小饭店', '炒鸡饭',
        '餐费', '螺蛳粉', '螺满香', '袁记云饺', '猪脚饭', '膳当家',
        '饺子', '陳八兩', '苏咔', 'Charlies', '很久以前',
        '马迭尔', '冰棍', '雪糕', '一鸣', '美宜佳', '可口可乐', '初晋', '书谱',
        '商行', '牛肉面', '牛肉汤', '黄焖鸡', '沙县',
        '兰州拉面', '过桥米线', '酸菜鱼', '烤鱼', '小龙虾', '海底捞',
        '呷哺呷哺', '巴奴', '凑凑', '捞王', '大龙燚', '蜀大侠',
        '7-11', '便利店', '全家', '罗森', 'FamilyMart', '便利蜂',
        '食尚面道', '水果', '果切', '鲜果', '水果'
    ],
    '交通': [
        # 出行方式
        '交通', '出行', '滴滴', '打车', '地铁', '公交', '高铁', '火车', '飞机',
        '机票', '动车', '城际', '轻轨', '出租车', '网约车', '顺风车',
        # 平台
        '携程', '去哪儿', '飞猪', '同程', '艺龙', '途牛', '马蜂窝',
        '铁路12306', '12306', '航旅纵横', '航班管家',
        '曹操出行', 'T3出行', '首汽约车', '神州专车', '花小猪', '高德打车',
        # 共享出行
        '共享单车', '哈啰', '青桔', '美团单车', '摩拜', '小蓝单车',
        '共享电单车', '骑安', '电动车',
        # 加油停车
        '加油', '停车', '过路费', 'ETC', '中国石化', '中国石油', '中海油',
        '壳牌', 'Shell', '加油站',
        # 航空公司
        '国航', '东航', '南航', '海航', '厦航', '深航', '川航', '春秋航空', '吉祥航空',
        # 火车相关
        '京铁列服', '列车', '车站', '候车'
    ],
    '住房': [
        # 租房
        '房租', '租房', '物业', '物业费', '房东',
        # 水电燃气
        '水费', '电费', '燃气', '燃气费', '暖气', '暖气费', '煤气',
        # 网络通信
        '宽带', '网费', '光纤',
        # 贷款
        '房贷', '月供', '按揭',
        # 住宿
        '住宿', '酒店', '民宿', '公寓', '旅馆', '宾馆', '青旅', '客栈',
        '如家', '汉庭', '7天', '锦江', '华住', '亚朵', '全季', '桔子',
        # 家居
        '家居', '家装', '宜家', 'IKEA', '储物', '收纳', '家具', '装修'
    ],
    '通讯': [
        # 话费
        '话费', '流量', '手机费', '电话费', '短信', '短信费', '通讯',
        # 运营商
        '中国移动', '中国联通', '中国电信', '移动', '联通', '电信',
        # 云服务
        'iCloud', '云服务', '云存储', 'iCloud+', 'Apple One'
    ],
    '医疗': [
        # 医院
        '医院', '门诊', '挂号', '诊所', '卫生院', '医疗中心',
        # 药品
        '药店', '药房', '药品', '医药', '大药房', '老百姓', '益丰', '一心堂',
        # 健康
        '医疗', '健康', '体检', '检查', '化验', '核酸',
        # 保健
        '保健', '口腔', '眼科', '牙科', '中医', '理疗', '按摩', '推拿',
        # 医保
        '医保', '医保支付'
    ],
    '娱乐': [
        # 游戏
        '娱乐', '游戏', 'Steam', 'Valve', 'Epic', '网易游戏', '腾讯游戏',
        'PlayStation', 'Xbox', 'Nintendo', '任天堂', '暴雪', 'Blizzard',
        # 影音
        '电影', '影院', '万达影城', 'CGV', '金逸', '大地影院', '博纳',
        '音乐', '演唱会', '音乐节', 'LiveHouse',
        # 视频会员
        '视频', '会员', 'VIP', '爱奇艺', '优酷', '腾讯视频', 'B站', '哔哩哔哩',
        '芒果TV', '搜狐视频', 'Netflix', 'Disney+',
        # 音乐会员
        '网易云', 'QQ音乐', '酷狗', '酷我', '咪咕音乐', 'Spotify', 'Apple Music',
        # 直播
        '直播', '抖音', '快手', '虎牙', '斗鱼', 'Twitch',
        # 其他娱乐
        '文化休闲', '凯路创新科技', 'Nuvei', '星际悦动',
        '门票', '票务', '公园', '景区', '游乐园', 'KTV', '密室', '剧本杀',
        '桌游', '网吧', '电竞', '健身房', '游泳', '瑜伽', '舞蹈'
    ],
    '购物': [
        # 电商平台
        '淘宝', '天猫', '京东', '拼多多', '唯品会', '苏宁', '国美', '当当',
        '亚马逊', '网易严选', '小米有品', '得物', 'POIZON',
        # 线下购物
        '购物', '超市', '商城', '百货', '大润发', '永辉', '沃尔玛', '家乐福',
        '盒马', '山姆', 'Costco', '麦德龙', '物美', '华润万家',
        # 服饰
        '服饰', '装扮', '优衣库', 'UNIQLO', 'ZARA', 'H&M', 'GAP', 'UR',
        '耐克', 'Nike', '阿迪达斯', 'Adidas', '李宁', '安踏', '特步',
        # 美妆
        '美容美发', '化妆品', '护肤', '美妆', '屈臣氏', '丝芙兰', '完美日记',
        # 母婴
        '母婴亲子', '母婴', '孩子王', '爱婴室',
        # 运动
        '运动户外', '迪卡侬', '运动装备',
        # 快递
        '邮政', '快递', '菜鸟', '京邦达', '顺丰', '圆通', '中通', '韵达', '申通',
        # 日用品
        '维达纸业', '网银在线', '日用品', '生活用品',
        '俪华企业', 'Vector Magic'
    ],
    '数码电器': [
        # 手机品牌
        '数码', '电器', '苹果', 'Apple', '华为', 'HUAWEI', '小米', 'Xiaomi',
        'OPPO', 'vivo', '荣耀', 'Honor', '三星', 'Samsung', '一加', 'OnePlus',
        'realme', 'iQOO', '魅族', 'Meizu', '中兴', 'ZTE',
        # 电脑品牌
        '联想', 'Lenovo', '戴尔', 'Dell', '惠普', 'HP', '华硕', 'ASUS',
        '宏碁', 'Acer', '微软', 'Microsoft', 'Surface', 'ThinkPad', 'MacBook',
        # 产品类型
        '手机', '电脑', '平板', 'iPad', 'iPhone', '耳机', 'AirPods',
        '充电', '充电器', '数据线', '配件', '键盘', '鼠标', '显示器',
        '电视', '冰箱', '洗衣机', '空调', '家电'
    ],
    '教育': [
        # 学校
        '教育', '学校', '大学', '学院', '中学', '小学', '幼儿园',
        '清华', '北大', '浙大',
        # 培训
        '培训', '课程', '网课', '在线教育', '学习', '考试', '考研', '考公',
        '新东方', '好未来', '学而思', '猿辅导', '作业帮', '高途',
        # 书籍
        '书籍', '图书', '书店', '当当', '京东图书', '中信出版', '人民邮电',
        # 学费
        '学费', '学杂费', '住宿费', '教材费',
        # 学术
        '研究生', '劳务费', '科研', '论文', '中国知网', '知网', 'CNKI',
        '万方', '维普', '学术',
        # 校园
        '后勤宝', '趣智校园', '校园卡', '饭卡', '一卡通充值'
    ],
    '转账': [
        '转账', '转存', '转支', '汇款', '红包', '微信转账', '支付宝转账', '群收款',
        '零花钱', '生活费'
    ],
    '理财': [
        # 基金
        '理财', '基金', '股票', '投资', '证券', '债券', '期货',
        '天天基金', '蚂蚁财富', '理财通', '招商银行理财',
        # 存款
        '定期', '存款', '活期', '大额存单', '结构性存款',
        '利息', '结息', '收益',
        # 银行理财
        '朝朝宝', '零钱通', '余额宝', '零钱宝', '活钱理财',
        # 数字货币
        '数字人民币', '数币', 'DCEP',
        # 定存
        '享定存', '智能存款'
    ],
    '还款': [
        '还款', '信用卡', '花呗', '借呗', '白条', '网商银行', '微粒贷',
        '分期', '账单', '最低还款', '全额还款'
    ],
    '公共服务': [
        '公共服务', '财政厅', '统一公共支付', '政务', '行政',
        '社保', '公积金', '税务', '个税', '车船税',
        '实名认证', '派博软件', '云晟物联网', '充值', '缴费',
        '水电煤', '生活缴费'
    ],
    '家庭转账': [
        '妈', '爸', '父亲', '母亲', '家人'
    ],
    '个人转账': [
        '导师', '老师'
    ],
    '工资收入': [
        '工资', '薪资', '代发款项', '劳务费', '奖金', '绩效', '补贴', '津贴'
    ],
    '其他': []
}


def categorize(description, counterparty='', direction='支出'):
    """根据描述和对方信息分类"""
    text = f"{description} {counterparty}".lower()
    
    # 收入特殊处理
    if direction == '收入':
        if any(kw in text for kw in ['工资', '薪资', '代发款项', '劳务费', '奖金', '绩效']):
            return '工资收入'
        if any(kw in text for kw in ['利息', '结息', '鼓励金', '收益']):
            return '理财收入'
        if any(kw in text for kw in ['退款', '退回', '退货']):
            return '退款'
        if any(kw in text for kw in ['转账', '转存', '汇款', '汇入']):
            return '转账收入'
        return '其他收入'
    
    # 支出分类 - 先匹配更具体的规则
    # 家庭转账优先
    for keyword in CATEGORY_RULES.get('家庭转账', []):
        if keyword.lower() in text:
            return '家庭转账'
    
    # 个人转账（导师等）
    for keyword in CATEGORY_RULES.get('个人转账', []):
        if keyword.lower() in text:
            return '个人转账'
    
    # 其他分类
    for category, keywords in CATEGORY_RULES.items():
        if category in ['工资收入', '其他', '家庭转账', '个人转账']:
            continue
        for keyword in keywords:
            if keyword.lower() in text:
                return category
    
    # 对于银行流水中的支付宝/微信支付，尝试根据对方名称细分
    if '支付宝（中国）网' in text or ('支付宝' in text and '还款' in text):
        return '还款'  # 支付宝还款
    
    return '其他'


def parse_alipay_csv(filepath):
    """解析支付宝CSV文件 - 包含收入和支出"""
    with open(filepath, 'r', encoding='gbk') as f:
        lines = f.readlines()
    
    data_start = 0
    for i, line in enumerate(lines):
        if '交易时间,交易分类' in line:
            data_start = i
            break
    
    records = []
    for line in lines[data_start+1:]:
        line = line.strip()
        if not line or line.startswith('-'):
            continue
        parts = line.split(',')
        if len(parts) >= 7:
            try:
                time_str = parts[0].strip()
                category = parts[1].strip()
                counterparty = parts[2].strip()
                description = parts[4].strip()
                direction = parts[5].strip()
                amount_str = parts[6].strip()
                status = parts[8].strip() if len(parts) > 8 else ''
                
                if direction == '不计收支' or '成功' not in status:
                    continue
                
                amount = float(amount_str)
                if amount == 0:
                    continue
                    
                records.append({
                    '日期': time_str[:10],
                    '时间': time_str,
                    '来源': '支付宝',
                    '交易对方': counterparty,
                    '描述': description,
                    '收支类型': direction,
                    '金额': amount,
                    '原始分类': category,
                    '分类': categorize(f"{category} {description}", counterparty, direction)
                })
            except:
                continue
    return records


def parse_wechat_xlsx(filepath):
    """解析微信支付Excel文件 - 包含收入和支出"""
    df = pd.read_excel(filepath, header=None)
    
    data_start = 0
    for i in range(len(df)):
        if df.iloc[i, 0] == '交易时间':
            data_start = i + 1
            break
    
    records = []
    for i in range(data_start, len(df)):
        row = df.iloc[i]
        try:
            time_str = str(row[0]).strip()
            if not time_str or time_str == 'nan':
                continue
            
            trans_type = str(row[1]).strip() if pd.notna(row[1]) else ''
            counterparty = str(row[2]).strip() if pd.notna(row[2]) else ''
            description = str(row[3]).strip() if pd.notna(row[3]) else ''
            direction_raw = str(row[4]).strip() if pd.notna(row[4]) else ''
            amount_str = str(row[5]).strip() if pd.notna(row[5]) else '0'
            status = str(row[7]).strip() if pd.notna(row[7]) else ''
            
            if '支出' in direction_raw or '支' in direction_raw:
                direction = '支出'
            elif '收入' in direction_raw or '收' in direction_raw:
                direction = '收入'
            else:
                continue
            
            if '成功' not in status and '已收钱' not in status and '已存入' not in status:
                continue
            
            amount_str = amount_str.replace('¥', '').replace(',', '').strip()
            amount = float(amount_str)
            if amount == 0:
                continue
            
            records.append({
                '日期': time_str[:10],
                '时间': time_str,
                '来源': '微信支付',
                '交易对方': counterparty,
                '描述': description,
                '收支类型': direction,
                '金额': amount,
                '原始分类': trans_type,
                '分类': categorize(f"{trans_type} {description}", counterparty, direction)
            })
        except:
            continue
    return records


def parse_cmb_pdf(filepath):
    """解析招商银行PDF - 包含收入和支出"""
    records = []
    with pdfplumber.open(filepath) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if not text:
                continue
            
            lines = text.split('\n')
            for line in lines:
                match = re.match(r'(\d{4}-\d{2}-\d{2})\s+CNY\s+([-\d,\.]+)\s+([-\d,\.]+)\s+(.+)', line)
                if match:
                    date = match.group(1)
                    amount_str = match.group(2).replace(',', '')
                    amount = float(amount_str)
                    description = match.group(4).strip()
                    
                    if amount == 0:
                        continue
                    
                    direction = '收入' if amount > 0 else '支出'
                    records.append({
                        '日期': date,
                        '时间': date,
                        '来源': '招商银行',
                        '交易对方': '',
                        '描述': description,
                        '收支类型': direction,
                        '金额': abs(amount),
                        '原始分类': '',
                        '分类': categorize(description, '', direction)
                    })
    return records


def parse_abc_pdf(filepath):
    """解析农业银行PDF - 包含收入和支出"""
    records = []
    with pdfplumber.open(filepath) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if not text:
                continue
            
            lines = text.split('\n')
            for line in lines:
                match = re.match(r'(\d{8})\s+(\d{6})?\s*(\S+)\s+([+-][\d,\.]+)\s+([\d,\.]+)\s+(.+)', line)
                if match:
                    date_str = match.group(1)
                    date = f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:8]}"
                    description = match.group(3).strip()
                    amount_str = match.group(4).replace(',', '')
                    amount = float(amount_str)
                    counterparty = match.group(6).split()[0] if match.group(6) else ''
                    
                    if amount == 0:
                        continue
                    
                    direction = '收入' if amount > 0 else '支出'
                    records.append({
                        '日期': date,
                        '时间': date,
                        '来源': '农业银行',
                        '交易对方': counterparty,
                        '描述': description,
                        '收支类型': direction,
                        '金额': abs(amount),
                        '原始分类': '',
                        '分类': categorize(description, counterparty, direction)
                    })
    return records


def auto_detect_files(directory='.'):
    """自动检测目录下的账单文件"""
    files = {
        'xlsx': [],
        'csv': [],
        'pdf': []
    }
    
    # 查找所有xlsx文件
    for f in glob.glob(os.path.join(directory, '*.xlsx')):
        files['xlsx'].append(f)
    
    # 查找所有csv文件
    for f in glob.glob(os.path.join(directory, '*.csv')):
        files['csv'].append(f)
    
    # 查找所有pdf文件
    for f in glob.glob(os.path.join(directory, '*.pdf')):
        files['pdf'].append(f)
    
    return files


def main():
    all_records = []
    
    # 自动检测当前目录下的账单文件
    print("正在扫描账单文件...")
    files = auto_detect_files('.')
    
    print(f"发现 {len(files['xlsx'])} 个Excel文件, {len(files['csv'])} 个CSV文件, {len(files['pdf'])} 个PDF文件\n")
    
    # 1. 解析CSV文件（支付宝）
    for csv_file in files['csv']:
        print(f"正在解析CSV: {os.path.basename(csv_file)}...")
        try:
            records = parse_alipay_csv(csv_file)
            all_records.extend(records)
            print(f"  -> {len(records)} 条记录")
        except Exception as e:
            print(f"  -> 解析失败: {e}")
    
    # 2. 解析Excel文件（微信支付）
    for xlsx_file in files['xlsx']:
        # 跳过输出文件
        if '汇总' in xlsx_file or '分析' in xlsx_file:
            continue
        print(f"正在解析Excel: {os.path.basename(xlsx_file)}...")
        try:
            records = parse_wechat_xlsx(xlsx_file)
            all_records.extend(records)
            print(f"  -> {len(records)} 条记录")
        except Exception as e:
            print(f"  -> 解析失败: {e}")
    
    # 3. 解析PDF文件（银行流水）
    for pdf_file in files['pdf']:
        print(f"正在解析PDF: {os.path.basename(pdf_file)}...")
        try:
            # 根据文件名判断银行类型
            filename = os.path.basename(pdf_file)
            if '招商' in filename or 'CMB' in filename.upper():
                records = parse_cmb_pdf(pdf_file)
            else:
                # 默认使用农业银行解析器（也适用于其他银行）
                records = parse_abc_pdf(pdf_file)
            all_records.extend(records)
            print(f"  -> {len(records)} 条记录")
        except Exception as e:
            print(f"  -> 解析失败: {e}")
    
    if not all_records:
        print("\n未找到有效的账单数据！")
        return
    
    # 创建DataFrame
    df = pd.DataFrame(all_records)
    df['日期'] = pd.to_datetime(df['日期'])
    df = df.sort_values('日期')
    
    # 过滤0元记录
    df = df[df['金额'] > 0]
    
    # 从数据中获取年份
    year = df['日期'].dt.year.mode()[0]  # 获取出现最多的年份
    
    # 保存完整流水表
    print("\n正在生成汇总表...")
    output_file = f'{year}年度账单汇总.xlsx'
    df.to_excel(output_file, index=False)
    print(f"已保存: {output_file} (共 {len(df)} 条记录)")
    
    # 分离收入和支出
    df_income = df[df['收支类型'] == '收入']
    df_expense = df[df['收支类型'] == '支出']
    
    # 排除理财类支出（理财是资金流转，不是真正支出）
    # 同时排除家庭转账、还款、个人转账（这些不是日常消费支出）
    exclude_categories = ['理财', '家庭转账', '还款', '个人转账']
    df_expense_real = df_expense[~df_expense['分类'].isin(exclude_categories)]
    
    # 对于转账（同学朋友），只统计金额<=200的
    df_expense_transfer = df_expense_real[(df_expense_real['分类'] == '转账') & (df_expense_real['金额'] > 200)]
    df_expense_real = df_expense_real[~((df_expense_real['分类'] == '转账') & (df_expense_real['金额'] > 200))]
    
    df_expense_excluded = df_expense[df_expense['分类'].isin(exclude_categories)]
    
    total_income = df_income['金额'].sum()
    total_expense = df_expense['金额'].sum()
    total_expense_real = df_expense_real['金额'].sum()
    total_excluded = df_expense_excluded['金额'].sum()
    total_transfer_excluded = df_expense_transfer['金额'].sum()
    
    # 生成报告
    print("\n" + "="*60)
    print(f"{year}年度收支总览")
    print("="*60)
    print(f"总收入: ¥{total_income:,.2f} ({len(df_income)} 笔)")
    print(f"日常支出: ¥{total_expense_real:,.2f} ({len(df_expense_real)} 笔)")
    print(f"不计入统计: ¥{total_excluded + total_transfer_excluded:,.2f}")
    print(f"  - 家庭转账/还款/个人转账: ¥{total_excluded:,.2f}")
    print(f"  - 大额转账(>200): ¥{total_transfer_excluded:,.2f}")
    print(f"净收支(日常): ¥{total_income - total_expense_real:,.2f}")
    
    # 收入分类统计
    print("\n" + "="*60)
    print("收入分类统计")
    print("="*60)
    if len(df_income) > 0:
        income_summary = df_income.groupby('分类')['金额'].agg(['sum', 'count']).round(2)
        income_summary.columns = ['总金额', '笔数']
        income_summary = income_summary.sort_values('总金额', ascending=False)
        income_summary['占比'] = (income_summary['总金额'] / total_income * 100).round(2).astype(str) + '%'
        print(income_summary.to_string())
    
    # 支出分类统计（排除理财）
    print("\n" + "="*60)
    print("支出分类统计")
    print("="*60)
    expense_summary = df_expense_real.groupby('分类')['金额'].agg(['sum', 'count']).round(2)
    expense_summary.columns = ['总金额', '笔数']
    expense_summary = expense_summary.sort_values('总金额', ascending=False)
    expense_summary['占比'] = (expense_summary['总金额'] / total_expense_real * 100).round(2).astype(str) + '%'
    print(expense_summary.to_string())
    
    # 月度收支趋势（排除理财）
    print("\n" + "="*60)
    print("月度收支趋势")
    print("="*60)
    df['月份'] = df['日期'].dt.to_period('M')
    monthly_income = df_income.groupby(df_income['日期'].dt.to_period('M'))['金额'].sum()
    monthly_expense = df_expense_real.groupby(df_expense_real['日期'].dt.to_period('M'))['金额'].sum()
    
    all_months = sorted(set(monthly_income.index) | set(monthly_expense.index))
    print(f"{'月份':<10} {'收入':>12} {'支出':>12} {'净收支':>12}")
    print("-" * 50)
    for month in all_months:
        inc = monthly_income.get(month, 0)
        exp = monthly_expense.get(month, 0)
        net = inc - exp
        print(f"{str(month):<10} ¥{inc:>10,.2f} ¥{exp:>10,.2f} ¥{net:>10,.2f}")
    
    # 各渠道统计（排除理财）
    print("\n" + "="*60)
    print("各渠道收支统计")
    print("="*60)
    for source in df['来源'].unique():
        source_df = df[df['来源'] == source]
        source_income = source_df[source_df['收支类型'] == '收入']['金额'].sum()
        source_expense_real = source_df[(source_df['收支类型'] == '支出') & (~source_df['分类'].isin(exclude_categories))]['金额'].sum()
        print(f"{source}: 收入 ¥{source_income:,.2f}, 支出 ¥{source_expense_real:,.2f}")
    
    # 保存详细报告
    report_file = f'{year}年度收支分析报告.txt'
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write("="*60 + "\n")
        f.write(f"{year}年度收支分析报告\n")
        f.write("="*60 + "\n\n")
        
        f.write("一、收支总览\n")
        f.write("-"*40 + "\n")
        f.write(f"总收入: ¥{total_income:,.2f} ({len(df_income)} 笔)\n")
        f.write(f"日常支出: ¥{total_expense_real:,.2f} ({len(df_expense_real)} 笔)\n")
        f.write(f"不计入统计: ¥{total_excluded + total_transfer_excluded:,.2f}\n")
        f.write(f"  - 家庭转账/还款/个人转账: ¥{total_excluded:,.2f}\n")
        f.write(f"  - 大额转账(>200): ¥{total_transfer_excluded:,.2f}\n")
        f.write(f"净收支(日常): ¥{total_income - total_expense_real:,.2f}\n\n")
        
        f.write("二、收入分类统计\n")
        f.write("-"*40 + "\n")
        if len(df_income) > 0:
            f.write(income_summary.to_string() + "\n\n")
        
        f.write("三、支出分类统计\n")
        f.write("-"*40 + "\n")
        f.write(expense_summary.to_string() + "\n\n")
        
        f.write("四、月度收支趋势\n")
        f.write("-"*40 + "\n")
        f.write(f"{'月份':<10} {'收入':>12} {'支出':>12} {'净收支':>12}\n")
        for month in all_months:
            inc = monthly_income.get(month, 0)
            exp = monthly_expense.get(month, 0)
            net = inc - exp
            f.write(f"{str(month):<10} ¥{inc:>10,.2f} ¥{exp:>10,.2f} ¥{net:>10,.2f}\n")
        
        f.write("\n五、各渠道收支统计\n")
        f.write("-"*40 + "\n")
        for source in df['来源'].unique():
            source_df = df[df['来源'] == source]
            source_income = source_df[source_df['收支类型'] == '收入']['金额'].sum()
            source_expense_real = source_df[(source_df['收支类型'] == '支出') & (~source_df['分类'].isin(exclude_categories))]['金额'].sum()
            f.write(f"{source}: 收入 ¥{source_income:,.2f}, 支出 ¥{source_expense_real:,.2f}\n")
        
        # 支出详细分析
        f.write("\n六、支出分类详细分析\n")
        f.write("-"*40 + "\n")
        for cat in ['餐饮', '交通', '住房', '通讯', '医疗', '娱乐', '购物', '数码电器', '教育', '公共服务', '转账', '其他']:
            cat_df = df_expense_real[df_expense_real['分类'] == cat]
            if len(cat_df) > 0:
                f.write(f"\n【{cat}】共 {len(cat_df)} 笔，合计 ¥{cat_df['金额'].sum():,.2f}\n")
                top5 = cat_df.nlargest(5, '金额')[['日期', '交易对方', '描述', '金额']]
                if len(top5) > 0:
                    f.write("  前5大支出:\n")
                    for _, row in top5.iterrows():
                        f.write(f"    {row['日期'].strftime('%Y-%m-%d')} {str(row['交易对方'])[:15]} ¥{row['金额']:.2f}\n")
        
        # 收入详细分析
        f.write("\n七、收入分类详细分析\n")
        f.write("-"*40 + "\n")
        for cat in df_income['分类'].unique():
            cat_df = df_income[df_income['分类'] == cat]
            if len(cat_df) > 0:
                f.write(f"\n【{cat}】共 {len(cat_df)} 笔，合计 ¥{cat_df['金额'].sum():,.2f}\n")
                top5 = cat_df.nlargest(5, '金额')[['日期', '交易对方', '描述', '金额']]
                if len(top5) > 0:
                    f.write("  前5大收入:\n")
                    for _, row in top5.iterrows():
                        f.write(f"    {row['日期'].strftime('%Y-%m-%d')} {str(row['交易对方'])[:15]} ¥{row['金额']:.2f}\n")
    
    print(f"\n已保存: {report_file}")
    
    # 生成图表
    generate_charts(df, df_income, df_expense_real, year, exclude_categories)


def generate_charts(df, df_income, df_expense_real, year, exclude_categories):
    """生成年度收支分析图表"""
    print("\n" + "="*60)
    print("正在生成图表...")
    print("="*60)
    
    # ========== 图表1: 收支分析报告 ==========
    fig = plt.figure(figsize=(16, 12))
    fig.suptitle(f'{year}年度收支分析报告', fontsize=20, fontweight='bold', y=0.98)
    
    # 1. 支出分类饼图
    ax1 = fig.add_subplot(2, 2, 1)
    expense_by_cat = df_expense_real.groupby('分类')['金额'].sum().sort_values(ascending=False)
    colors = plt.cm.Set3(range(len(expense_by_cat)))
    wedges, texts, autotexts = ax1.pie(expense_by_cat, labels=expense_by_cat.index, autopct='%1.1f%%',
                                        colors=colors, startangle=90, pctdistance=0.75)
    ax1.set_title(f'日常支出分类分布\n总计: ¥{expense_by_cat.sum():,.0f}', fontsize=14, fontweight='bold')
    for autotext in autotexts:
        autotext.set_fontsize(8)
    
    # 2. 月度收支趋势
    ax2 = fig.add_subplot(2, 2, 2)
    df_expense_real_copy = df_expense_real.copy()
    df_income_copy = df_income.copy()
    df_expense_real_copy['月份'] = df_expense_real_copy['日期'].dt.to_period('M')
    df_income_copy['月份'] = df_income_copy['日期'].dt.to_period('M')
    
    monthly_income = df_income_copy.groupby('月份')['金额'].sum()
    monthly_expense = df_expense_real_copy.groupby('月份')['金额'].sum()
    
    months = sorted(set(monthly_income.index) | set(monthly_expense.index))
    month_labels = [str(m) for m in months]
    income_values = [monthly_income.get(m, 0) for m in months]
    expense_values = [monthly_expense.get(m, 0) for m in months]
    
    x = range(len(months))
    width = 0.35
    ax2.bar([i - width/2 for i in x], income_values, width, label='收入', color='#4CAF50', alpha=0.8)
    ax2.bar([i + width/2 for i in x], expense_values, width, label='支出', color='#F44336', alpha=0.8)
    
    ax2.set_xlabel('月份', fontsize=12)
    ax2.set_ylabel('金额 (元)', fontsize=12)
    ax2.set_title('月度收支趋势', fontsize=14, fontweight='bold')
    ax2.set_xticks(x)
    ax2.set_xticklabels([m[-2:] + '月' for m in month_labels], fontsize=10)
    ax2.legend(loc='upper right')
    ax2.grid(axis='y', alpha=0.3)
    
    # 3. 支出分类柱状图
    ax3 = fig.add_subplot(2, 2, 3)
    expense_sorted = expense_by_cat.sort_values(ascending=True)
    colors_bar = plt.cm.Paired(range(len(expense_sorted)))
    bars = ax3.barh(expense_sorted.index, expense_sorted.values, color=colors_bar)
    ax3.set_xlabel('金额 (元)', fontsize=12)
    ax3.set_title('各类别支出金额', fontsize=14, fontweight='bold')
    
    for bar, val in zip(bars, expense_sorted.values):
        ax3.text(val + 200, bar.get_y() + bar.get_height()/2, f'¥{val:,.0f}', 
                 va='center', fontsize=9)
    ax3.set_xlim(0, expense_sorted.max() * 1.15)
    
    # 4. 收支总览
    ax4 = fig.add_subplot(2, 2, 4)
    total_income = df_income['金额'].sum()
    total_expense_real = df_expense_real['金额'].sum()
    net = total_income - total_expense_real
    
    categories = ['总收入', '日常支出', '净收支']
    values = [total_income, total_expense_real, net]
    colors_summary = ['#4CAF50', '#F44336', '#2196F3' if net >= 0 else '#FF9800']
    
    bars = ax4.bar(categories, values, color=colors_summary, width=0.6)
    ax4.set_ylabel('金额 (元)', fontsize=12)
    ax4.set_title('年度收支总览', fontsize=14, fontweight='bold')
    ax4.grid(axis='y', alpha=0.3)
    
    for bar, val in zip(bars, values):
        ax4.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 2000, 
                 f'¥{val:,.0f}', ha='center', fontsize=11, fontweight='bold')
    
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    chart1_file = f'{year}年度收支分析图表.png'
    plt.savefig(chart1_file, dpi=150, bbox_inches='tight', facecolor='white')
    print(f'已保存: {chart1_file}')
    plt.close()
    
    # ========== 图表2: 详细分析 ==========
    fig2 = plt.figure(figsize=(16, 10))
    fig2.suptitle(f'{year}年度支出详细分析', fontsize=18, fontweight='bold', y=0.98)
    
    # 1. 餐饮支出月度趋势
    ax5 = fig2.add_subplot(2, 2, 1)
    df_food = df_expense_real[df_expense_real['分类'] == '餐饮'].copy()
    if len(df_food) > 0:
        df_food['月份'] = df_food['日期'].dt.to_period('M')
        monthly_food = df_food.groupby('月份')['金额'].sum()
        months_food = [str(m)[-2:] + '月' for m in monthly_food.index]
        ax5.plot(months_food, monthly_food.values, marker='o', linewidth=2, markersize=8, color='#FF5722')
        ax5.fill_between(range(len(months_food)), monthly_food.values, alpha=0.3, color='#FF5722')
        ax5.set_xlabel('月份', fontsize=12)
        ax5.set_ylabel('金额 (元)', fontsize=12)
        ax5.set_title(f'餐饮支出月度趋势 (总计: ¥{monthly_food.sum():,.0f})', fontsize=14, fontweight='bold')
        ax5.grid(alpha=0.3)
        plt.setp(ax5.xaxis.get_majorticklabels(), rotation=45)
    
    # 2. 交通支出月度趋势
    ax6 = fig2.add_subplot(2, 2, 2)
    df_transport = df_expense_real[df_expense_real['分类'] == '交通'].copy()
    if len(df_transport) > 0:
        df_transport['月份'] = df_transport['日期'].dt.to_period('M')
        monthly_transport = df_transport.groupby('月份')['金额'].sum()
        months_trans = [str(m)[-2:] + '月' for m in monthly_transport.index]
        ax6.plot(months_trans, monthly_transport.values, marker='s', linewidth=2, markersize=8, color='#2196F3')
        ax6.fill_between(range(len(months_trans)), monthly_transport.values, alpha=0.3, color='#2196F3')
        ax6.set_xlabel('月份', fontsize=12)
        ax6.set_ylabel('金额 (元)', fontsize=12)
        ax6.set_title(f'交通支出月度趋势 (总计: ¥{monthly_transport.sum():,.0f})', fontsize=14, fontweight='bold')
        ax6.grid(alpha=0.3)
        plt.setp(ax6.xaxis.get_majorticklabels(), rotation=45)
    
    # 3. 各渠道支出占比
    ax7 = fig2.add_subplot(2, 2, 3)
    source_expense = df_expense_real.groupby('来源')['金额'].sum().sort_values(ascending=False)
    colors_source = ['#FF9800', '#4CAF50', '#9C27B0', '#00BCD4']
    ax7.pie(source_expense, labels=source_expense.index, autopct='%1.1f%%',
            colors=colors_source[:len(source_expense)], startangle=90)
    ax7.set_title('各渠道支出占比', fontsize=14, fontweight='bold')
    
    # 4. 支出笔数统计
    ax8 = fig2.add_subplot(2, 2, 4)
    expense_count = df_expense_real.groupby('分类').size().sort_values(ascending=True)
    colors_count = plt.cm.Pastel1(range(len(expense_count)))
    bars = ax8.barh(expense_count.index, expense_count.values, color=colors_count)
    ax8.set_xlabel('笔数', fontsize=12)
    ax8.set_title('各类别支出笔数', fontsize=14, fontweight='bold')
    
    for bar, val in zip(bars, expense_count.values):
        ax8.text(val + 5, bar.get_y() + bar.get_height()/2, f'{val}笔', 
                 va='center', fontsize=9)
    
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    chart2_file = f'{year}年度支出详细分析图表.png'
    plt.savefig(chart2_file, dpi=150, bbox_inches='tight', facecolor='white')
    print(f'已保存: {chart2_file}')
    plt.close()
    
    # ========== 图表3: 年度十大消费支出 ==========
    fig3 = plt.figure(figsize=(12, 8))
    fig3.suptitle(f'{year}年度十大消费支出', fontsize=18, fontweight='bold', y=0.98)
    
    ax9 = fig3.add_subplot(1, 1, 1)
    top10 = df_expense_real.nlargest(10, '金额')[['日期', '交易对方', '金额', '分类']]
    top10 = top10.iloc[::-1]
    
    labels = [f"{row['日期'].strftime('%m/%d')} {str(row['交易对方'])[:10]}" for _, row in top10.iterrows()]
    values = top10['金额'].values
    colors_top = plt.cm.Reds([(i+3)/13 for i in range(10)])
    
    bars = ax9.barh(range(len(labels)), values, color=colors_top)
    ax9.set_yticks(range(len(labels)))
    ax9.set_yticklabels(labels, fontsize=10)
    ax9.set_xlabel('金额 (元)', fontsize=12)
    ax9.set_title('年度最高十笔消费', fontsize=14, fontweight='bold')
    
    for bar, val in zip(bars, values):
        ax9.text(val + 50, bar.get_y() + bar.get_height()/2, f'¥{val:,.0f}', 
                 va='center', fontsize=10, fontweight='bold')
    
    ax9.set_xlim(0, max(values) * 1.15)
    ax9.invert_yaxis()
    
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    chart3_file = f'{year}年度十大消费支出.png'
    plt.savefig(chart3_file, dpi=150, bbox_inches='tight', facecolor='white')
    print(f'已保存: {chart3_file}')
    plt.close()
    
    # ========== 图表4: 餐饮交通Top5 ==========
    fig4 = plt.figure(figsize=(14, 6))
    fig4.suptitle(f'{year}年度餐饮与交通Top5消费', fontsize=18, fontweight='bold', y=0.98)
    
    # 餐饮Top5
    ax10 = fig4.add_subplot(1, 2, 1)
    food_top5 = df_expense_real[df_expense_real['分类'] == '餐饮'].nlargest(5, '金额')[['日期', '交易对方', '金额']]
    if len(food_top5) > 0:
        food_top5 = food_top5.iloc[::-1]
        food_labels = [f"{row['日期'].strftime('%m/%d')} {str(row['交易对方'])[:8]}" for _, row in food_top5.iterrows()]
        food_values = food_top5['金额'].values
        colors_food = plt.cm.Oranges([(i+2)/7 for i in range(len(food_top5))])
        
        bars_food = ax10.barh(range(len(food_labels)), food_values, color=colors_food)
        ax10.set_yticks(range(len(food_labels)))
        ax10.set_yticklabels(food_labels, fontsize=10)
        ax10.set_xlabel('金额 (元)', fontsize=12)
        ax10.set_title('餐饮Top5', fontsize=14, fontweight='bold')
        
        for bar, val in zip(bars_food, food_values):
            ax10.text(val + 5, bar.get_y() + bar.get_height()/2, f'¥{val:,.0f}', 
                     va='center', fontsize=10)
        ax10.set_xlim(0, max(food_values) * 1.2)
        ax10.invert_yaxis()
    
    # 交通Top5
    ax11 = fig4.add_subplot(1, 2, 2)
    trans_top5 = df_expense_real[df_expense_real['分类'] == '交通'].nlargest(5, '金额')[['日期', '交易对方', '金额']]
    if len(trans_top5) > 0:
        trans_top5 = trans_top5.iloc[::-1]
        trans_labels = [f"{row['日期'].strftime('%m/%d')} {str(row['交易对方'])[:8]}" for _, row in trans_top5.iterrows()]
        trans_values = trans_top5['金额'].values
        colors_trans = plt.cm.Blues([(i+2)/7 for i in range(len(trans_top5))])
        
        bars_trans = ax11.barh(range(len(trans_labels)), trans_values, color=colors_trans)
        ax11.set_yticks(range(len(trans_labels)))
        ax11.set_yticklabels(trans_labels, fontsize=10)
        ax11.set_xlabel('金额 (元)', fontsize=12)
        ax11.set_title('交通Top5', fontsize=14, fontweight='bold')
        
        for bar, val in zip(bars_trans, trans_values):
            ax11.text(val + 20, bar.get_y() + bar.get_height()/2, f'¥{val:,.0f}', 
                     va='center', fontsize=10)
        ax11.set_xlim(0, max(trans_values) * 1.2)
        ax11.invert_yaxis()
    
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    chart4_file = f'{year}年度餐饮交通Top5.png'
    plt.savefig(chart4_file, dpi=150, bbox_inches='tight', facecolor='white')
    print(f'已保存: {chart4_file}')
    plt.close()
    
    # ========== 图表5: 购物Top5 ==========
    fig5 = plt.figure(figsize=(10, 6))
    fig5.suptitle(f'{year}年度购物Top5消费', fontsize=18, fontweight='bold', y=0.98)
    
    ax12 = fig5.add_subplot(1, 1, 1)
    shopping_top5 = df_expense_real[df_expense_real['分类'] == '购物'].nlargest(5, '金额')[['日期', '交易对方', '金额']]
    
    if len(shopping_top5) > 0:
        shopping_labels = [f"{row['日期'].strftime('%m/%d')} {str(row['交易对方'])[:10]}" for _, row in shopping_top5.iterrows()]
        shopping_values = shopping_top5['金额'].values
        colors_shop = plt.cm.Purples([(i+3)/8 for i in range(len(shopping_top5))])[::-1]
        
        y_positions = list(range(len(shopping_labels)-1, -1, -1))
        bars_shop = ax12.barh(y_positions, shopping_values, color=colors_shop)
        
        ax12.set_yticks(y_positions)
        ax12.set_yticklabels(shopping_labels, fontsize=11)
        ax12.set_xlabel('金额 (元)', fontsize=12)
        ax12.set_title('购物Top5', fontsize=14, fontweight='bold')
        
        for bar, val in zip(bars_shop, shopping_values):
            ax12.text(val + 20, bar.get_y() + bar.get_height()/2, f'¥{val:,.0f}', 
                     va='center', fontsize=11, fontweight='bold')
        
        ax12.set_xlim(0, max(shopping_values) * 1.15)
        ax12.grid(axis='x', alpha=0.3)
    
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    chart5_file = f'{year}年度购物Top5.png'
    plt.savefig(chart5_file, dpi=150, bbox_inches='tight', facecolor='white')
    print(f'已保存: {chart5_file}')
    plt.close()
    
    print(f'\n{year}年度所有图表生成完成!')


if __name__ == '__main__':
    main()
