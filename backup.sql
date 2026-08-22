--
-- PostgreSQL database dump
--

\restrict iTQDPkhaWatxUgUDniBqvYS9eYRp8Tpmvxum9ThMSu64bd87AZ2bxd9d821D8sN

-- Dumped from database version 18.6 (Debian 18.6-1.pgdg13+2)
-- Dumped by pg_dump version 18.4

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: admin_audit_logs; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.admin_audit_logs (
    id bigint NOT NULL,
    admin_id bigint NOT NULL,
    action character varying(100) NOT NULL,
    details text NOT NULL,
    created_at timestamp without time zone NOT NULL
);


--
-- Name: admin_audit_logs_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.admin_audit_logs_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: admin_audit_logs_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.admin_audit_logs_id_seq OWNED BY public.admin_audit_logs.id;


--
-- Name: alembic_version; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.alembic_version (
    version_num character varying(64) NOT NULL
);


--
-- Name: balance_transactions; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.balance_transactions (
    id bigint NOT NULL,
    student_id bigint NOT NULL,
    amount bigint NOT NULL,
    transaction_type character varying(50) NOT NULL,
    description text NOT NULL,
    created_at timestamp without time zone DEFAULT now() NOT NULL,
    payment_id bigint,
    purchase_id bigint,
    CONSTRAINT check_transaction_amount_nonzero CHECK ((amount <> 0))
);


--
-- Name: balance_transactions_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.balance_transactions_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: balance_transactions_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.balance_transactions_id_seq OWNED BY public.balance_transactions.id;


--
-- Name: content_blocks; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.content_blocks (
    id bigint NOT NULL,
    lesson_id bigint NOT NULL,
    block_order integer DEFAULT 1 NOT NULL,
    block_type character varying(50) DEFAULT 'text'::character varying NOT NULL,
    text_content text,
    file_ref text,
    tg_chat_id character varying(100),
    tg_message_id bigint,
    caption text,
    created_at timestamp without time zone DEFAULT now() NOT NULL
);


--
-- Name: content_blocks_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.content_blocks_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: content_blocks_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.content_blocks_id_seq OWNED BY public.content_blocks.id;


--
-- Name: content_references; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.content_references (
    id bigint NOT NULL,
    content_type character varying(50) NOT NULL,
    text_content text,
    tg_chat_id character varying(100),
    tg_message_id bigint,
    file_ref text,
    caption character varying(200),
    created_at timestamp without time zone DEFAULT now() NOT NULL,
    updated_at timestamp without time zone DEFAULT now() NOT NULL,
    source character varying(50) DEFAULT 'MANUAL'::character varying
);


--
-- Name: content_references_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.content_references_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: content_references_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.content_references_id_seq OWNED BY public.content_references.id;


--
-- Name: course_purchases; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.course_purchases (
    id bigint NOT NULL,
    student_id bigint NOT NULL,
    course_id bigint NOT NULL,
    amount bigint NOT NULL,
    status character varying(50) DEFAULT 'PENDING'::character varying NOT NULL,
    created_at timestamp without time zone DEFAULT now() NOT NULL,
    completed_at timestamp without time zone,
    CONSTRAINT check_purchase_amount_nonnegative CHECK ((amount >= 0))
);


--
-- Name: course_purchases_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.course_purchases_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: course_purchases_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.course_purchases_id_seq OWNED BY public.course_purchases.id;


--
-- Name: courses; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.courses (
    id bigint NOT NULL,
    title character varying(200) NOT NULL,
    description text NOT NULL,
    image_ref character varying(300),
    price integer DEFAULT 0 NOT NULL,
    is_free boolean DEFAULT true NOT NULL,
    created_at timestamp without time zone DEFAULT now() NOT NULL,
    updated_at timestamp without time zone DEFAULT now() NOT NULL,
    status character varying(50) DEFAULT 'DRAFT'::character varying NOT NULL
);


--
-- Name: courses_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.courses_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: courses_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.courses_id_seq OWNED BY public.courses.id;


--
-- Name: enrollments; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.enrollments (
    id bigint NOT NULL,
    student_id bigint NOT NULL,
    course_id bigint NOT NULL,
    access_type character varying(50) DEFAULT 'FREE'::character varying NOT NULL,
    status character varying(50) DEFAULT 'ACTIVE'::character varying NOT NULL,
    created_at timestamp without time zone DEFAULT now() NOT NULL,
    updated_at timestamp without time zone DEFAULT now() NOT NULL,
    last_accessed_at timestamp without time zone,
    completed_at timestamp without time zone
);


--
-- Name: enrollments_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.enrollments_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: enrollments_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.enrollments_id_seq OWNED BY public.enrollments.id;


--
-- Name: learning_progress; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.learning_progress (
    id bigint NOT NULL,
    student_id bigint NOT NULL,
    course_id bigint NOT NULL,
    lesson_id bigint NOT NULL,
    completed boolean DEFAULT true NOT NULL,
    completed_at timestamp without time zone DEFAULT now(),
    created_at timestamp without time zone DEFAULT now() NOT NULL,
    updated_at timestamp without time zone DEFAULT now() NOT NULL
);


--
-- Name: learning_progress_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.learning_progress_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: learning_progress_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.learning_progress_id_seq OWNED BY public.learning_progress.id;


--
-- Name: lessons; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.lessons (
    id bigint NOT NULL,
    course_id bigint NOT NULL,
    title character varying(200) NOT NULL,
    description text,
    content_type character varying(50) DEFAULT 'text'::character varying NOT NULL,
    content_ref text NOT NULL,
    lesson_order integer NOT NULL,
    created_at timestamp without time zone DEFAULT now() NOT NULL,
    updated_at timestamp without time zone DEFAULT now() NOT NULL,
    content_reference_id bigint,
    status character varying(50) DEFAULT 'PUBLISHED'::character varying NOT NULL,
    content_source character varying(50) DEFAULT 'MANUAL'::character varying
);


--
-- Name: lessons_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.lessons_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: lessons_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.lessons_id_seq OWNED BY public.lessons.id;


--
-- Name: payment_requests; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.payment_requests (
    id bigint NOT NULL,
    student_id bigint NOT NULL,
    amount bigint NOT NULL,
    screenshot_ref character varying(300) NOT NULL,
    status character varying(50) DEFAULT 'PENDING'::character varying NOT NULL,
    created_at timestamp without time zone DEFAULT now() NOT NULL,
    reviewed_at timestamp without time zone,
    reviewed_by bigint,
    rejection_reason text,
    CONSTRAINT check_payment_amount_positive CHECK ((amount > 0))
);


--
-- Name: payment_requests_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.payment_requests_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: payment_requests_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.payment_requests_id_seq OWNED BY public.payment_requests.id;


--
-- Name: promo_code_usages; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.promo_code_usages (
    id bigint NOT NULL,
    student_id bigint NOT NULL,
    promo_code_id bigint NOT NULL,
    used_at timestamp without time zone DEFAULT now() NOT NULL
);


--
-- Name: promo_code_usages_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.promo_code_usages_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: promo_code_usages_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.promo_code_usages_id_seq OWNED BY public.promo_code_usages.id;


--
-- Name: promo_codes; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.promo_codes (
    id bigint NOT NULL,
    code character varying(50) NOT NULL,
    promo_type character varying(50) NOT NULL,
    value bigint NOT NULL,
    max_uses integer,
    uses_count integer DEFAULT 0 NOT NULL,
    expires_at timestamp without time zone,
    is_active boolean DEFAULT true NOT NULL,
    created_at timestamp without time zone DEFAULT now() NOT NULL
);


--
-- Name: promo_codes_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.promo_codes_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: promo_codes_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.promo_codes_id_seq OWNED BY public.promo_codes.id;


--
-- Name: referrals; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.referrals (
    id bigint NOT NULL,
    referrer_id bigint NOT NULL,
    referred_id bigint NOT NULL,
    created_at timestamp without time zone DEFAULT now() NOT NULL,
    CONSTRAINT check_referrer_not_self CHECK ((referrer_id <> referred_id))
);


--
-- Name: referrals_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.referrals_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: referrals_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.referrals_id_seq OWNED BY public.referrals.id;


--
-- Name: students; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.students (
    id bigint NOT NULL,
    telegram_id bigint NOT NULL,
    username character varying(100),
    first_name character varying(150) NOT NULL,
    last_name character varying(150),
    role character varying(50) DEFAULT 'student'::character varying NOT NULL,
    status character varying(50) DEFAULT 'active'::character varying NOT NULL,
    created_at timestamp without time zone DEFAULT now() NOT NULL,
    updated_at timestamp without time zone DEFAULT now() NOT NULL,
    balance bigint DEFAULT '0'::bigint NOT NULL,
    referral_code character varying(50) NOT NULL,
    last_active_at timestamp without time zone
);


--
-- Name: students_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.students_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: students_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.students_id_seq OWNED BY public.students.id;


--
-- Name: system_settings; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.system_settings (
    key character varying(100) NOT NULL,
    value text NOT NULL
);


--
-- Name: admin_audit_logs id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.admin_audit_logs ALTER COLUMN id SET DEFAULT nextval('public.admin_audit_logs_id_seq'::regclass);


--
-- Name: balance_transactions id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.balance_transactions ALTER COLUMN id SET DEFAULT nextval('public.balance_transactions_id_seq'::regclass);


--
-- Name: content_blocks id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.content_blocks ALTER COLUMN id SET DEFAULT nextval('public.content_blocks_id_seq'::regclass);


--
-- Name: content_references id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.content_references ALTER COLUMN id SET DEFAULT nextval('public.content_references_id_seq'::regclass);


--
-- Name: course_purchases id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.course_purchases ALTER COLUMN id SET DEFAULT nextval('public.course_purchases_id_seq'::regclass);


--
-- Name: courses id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.courses ALTER COLUMN id SET DEFAULT nextval('public.courses_id_seq'::regclass);


--
-- Name: enrollments id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.enrollments ALTER COLUMN id SET DEFAULT nextval('public.enrollments_id_seq'::regclass);


--
-- Name: learning_progress id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.learning_progress ALTER COLUMN id SET DEFAULT nextval('public.learning_progress_id_seq'::regclass);


--
-- Name: lessons id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.lessons ALTER COLUMN id SET DEFAULT nextval('public.lessons_id_seq'::regclass);


--
-- Name: payment_requests id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.payment_requests ALTER COLUMN id SET DEFAULT nextval('public.payment_requests_id_seq'::regclass);


--
-- Name: promo_code_usages id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.promo_code_usages ALTER COLUMN id SET DEFAULT nextval('public.promo_code_usages_id_seq'::regclass);


--
-- Name: promo_codes id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.promo_codes ALTER COLUMN id SET DEFAULT nextval('public.promo_codes_id_seq'::regclass);


--
-- Name: referrals id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.referrals ALTER COLUMN id SET DEFAULT nextval('public.referrals_id_seq'::regclass);


--
-- Name: students id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.students ALTER COLUMN id SET DEFAULT nextval('public.students_id_seq'::regclass);


--
-- Data for Name: admin_audit_logs; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.admin_audit_logs (id, admin_id, action, details, created_at) FROM stdin;
1	8751649443	CREATE_COURSE	Created course 1: Super Miya | Davron Turdiyev (Price: 0, Status: DRAFT)	2026-08-22 14:45:23.507498
2	8751649443	CREATE_COURSE	Created course 2: Super Miya | Davron Turdiyev (Price: 5000, Status: DRAFT)	2026-08-22 14:49:10.619222
3	8751649443	ARCHIVE_COURSE	Archived course 1	2026-08-22 14:49:24.811612
\.


--
-- Data for Name: alembic_version; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.alembic_version (version_num) FROM stdin;
018_add_student_last_active_at
\.


--
-- Data for Name: balance_transactions; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.balance_transactions (id, student_id, amount, transaction_type, description, created_at, payment_id, purchase_id) FROM stdin;
1	1	50000	DEPOSIT	Promo-kod: SKILLSTAR	2026-08-22 15:17:19.513548	\N	\N
2	3	50000	DEPOSIT	Promo-kod: SKILLSTAR	2026-08-22 15:24:08.947523	\N	\N
3	4	50000	DEPOSIT	Promo-kod: SKILLSTAR	2026-08-22 15:24:22.485081	\N	\N
4	6	50000	DEPOSIT	Promo-kod: SKILLSTAR	2026-08-22 15:24:41.491525	\N	\N
5	9	50000	DEPOSIT	Promo-kod: SKILLSTAR	2026-08-22 15:25:18.085769	\N	\N
6	10	50000	DEPOSIT	Promo-kod: SKILLSTAR	2026-08-22 15:26:06.301941	\N	\N
7	12	50000	DEPOSIT	Promo-kod: SKILLSTAR	2026-08-22 15:26:53.441732	\N	\N
8	13	50000	DEPOSIT	Promo-kod: SKILLSTAR	2026-08-22 15:27:22.328126	\N	\N
9	14	50000	DEPOSIT	Promo-kod: SKILLSTAR	2026-08-22 15:28:13.906676	\N	\N
10	8	50000	DEPOSIT	Promo-kod: SKILLSTAR	2026-08-22 15:28:42.532716	\N	\N
11	18	50000	DEPOSIT	Promo-kod: SKILLSTAR	2026-08-22 15:31:15.259659	\N	\N
12	21	50000	DEPOSIT	Promo-kod: SKILLSTAR	2026-08-22 15:33:43.130347	\N	\N
13	25	50000	DEPOSIT	Promo-kod: SKILLSTAR	2026-08-22 15:48:32.659962	\N	\N
14	23	50000	DEPOSIT	Promo-kod: SKILLSTAR	2026-08-22 15:49:29.464299	\N	\N
15	26	50000	DEPOSIT	Promo-kod: SKILLSTAR	2026-08-22 15:49:30.688234	\N	\N
16	24	50000	DEPOSIT	Promo-kod: SKILLSTAR	2026-08-22 15:50:24.270656	\N	\N
17	27	50000	DEPOSIT	Promo-kod: SKILLSTAR	2026-08-22 15:51:06.160678	\N	\N
18	31	50000	DEPOSIT	Promo-kod: SKILLSTAR	2026-08-22 16:16:05.910122	\N	\N
19	35	50000	DEPOSIT	Promo-kod: SKILLSTAR	2026-08-22 16:45:57.92541	\N	\N
20	38	50000	DEPOSIT	Promo-kod: SKILLSTAR	2026-08-22 17:08:29.732259	\N	\N
\.


--
-- Data for Name: content_blocks; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.content_blocks (id, lesson_id, block_order, block_type, text_content, file_ref, tg_chat_id, tg_message_id, caption, created_at) FROM stdin;
\.


--
-- Data for Name: content_references; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.content_references (id, content_type, text_content, tg_chat_id, tg_message_id, file_ref, caption, created_at, updated_at, source) FROM stdin;
\.


--
-- Data for Name: course_purchases; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.course_purchases (id, student_id, course_id, amount, status, created_at, completed_at) FROM stdin;
\.


--
-- Data for Name: courses; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.courses (id, title, description, image_ref, price, is_free, created_at, updated_at, status) FROM stdin;
2	Super Miya | Davron Turdiyev	Support : @xxwhe	\N	5000	f	2026-08-22 14:49:10.613339	2026-08-22 14:49:10.613343	DRAFT
1	Super Miya | Davron Turdiyev	Support : @xxwhe	\N	0	t	2026-08-22 14:45:23.393807	2026-08-22 14:49:24.808145	ARCHIVED
\.


--
-- Data for Name: enrollments; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.enrollments (id, student_id, course_id, access_type, status, created_at, updated_at, last_accessed_at, completed_at) FROM stdin;
\.


--
-- Data for Name: learning_progress; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.learning_progress (id, student_id, course_id, lesson_id, completed, completed_at, created_at, updated_at) FROM stdin;
\.


--
-- Data for Name: lessons; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.lessons (id, course_id, title, description, content_type, content_ref, lesson_order, created_at, updated_at, content_reference_id, status, content_source) FROM stdin;
\.


--
-- Data for Name: payment_requests; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.payment_requests (id, student_id, amount, screenshot_ref, status, created_at, reviewed_at, reviewed_by, rejection_reason) FROM stdin;
\.


--
-- Data for Name: promo_code_usages; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.promo_code_usages (id, student_id, promo_code_id, used_at) FROM stdin;
1	1	1	2026-08-22 15:17:19.510234
2	3	1	2026-08-22 15:24:08.946571
3	4	1	2026-08-22 15:24:22.484649
4	6	1	2026-08-22 15:24:41.491007
5	9	1	2026-08-22 15:25:18.085147
6	10	1	2026-08-22 15:26:06.301508
7	12	1	2026-08-22 15:26:53.441295
8	13	1	2026-08-22 15:27:22.327656
9	14	1	2026-08-22 15:28:13.90623
10	8	1	2026-08-22 15:28:42.532107
11	18	1	2026-08-22 15:31:15.259112
12	21	1	2026-08-22 15:33:43.129975
13	25	1	2026-08-22 15:48:32.659466
14	23	1	2026-08-22 15:49:29.463915
15	26	1	2026-08-22 15:49:30.687792
16	24	1	2026-08-22 15:50:24.27013
17	27	1	2026-08-22 15:51:06.160264
18	31	1	2026-08-22 16:16:05.909681
19	35	1	2026-08-22 16:45:57.924586
20	38	1	2026-08-22 17:08:29.730592
\.


--
-- Data for Name: promo_codes; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.promo_codes (id, code, promo_type, value, max_uses, uses_count, expires_at, is_active, created_at) FROM stdin;
1	SKILLSTAR	BALANCE	50000	20	20	\N	t	2026-08-22 15:07:02.252603
\.


--
-- Data for Name: referrals; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.referrals (id, referrer_id, referred_id, created_at) FROM stdin;
1	3	9	2026-08-22 15:25:06.383018
2	3	10	2026-08-22 15:25:49.554758
3	1	11	2026-08-22 15:26:01.786858
4	3	12	2026-08-22 15:26:19.875419
5	3	13	2026-08-22 15:27:09.535607
6	4	14	2026-08-22 15:27:40.350656
7	1	15	2026-08-22 15:28:30.851999
8	1	16	2026-08-22 15:29:15.871811
9	1	17	2026-08-22 15:29:38.622578
10	1	18	2026-08-22 15:30:26.899848
11	1	19	2026-08-22 15:30:33.190267
12	1	20	2026-08-22 15:31:43.423951
13	1	21	2026-08-22 15:33:05.559426
14	1	22	2026-08-22 15:33:26.073737
15	1	23	2026-08-22 15:46:45.625922
16	1	24	2026-08-22 15:47:07.275767
17	1	25	2026-08-22 15:48:17.209017
18	1	27	2026-08-22 15:50:14.153722
19	1	28	2026-08-22 15:51:34.926372
20	1	29	2026-08-22 15:54:22.355459
21	1	30	2026-08-22 15:59:55.522863
22	1	31	2026-08-22 16:15:51.879737
23	1	32	2026-08-22 16:17:34.793379
24	1	33	2026-08-22 16:34:38.166101
25	1	34	2026-08-22 16:37:43.228845
26	1	35	2026-08-22 16:43:32.133059
27	1	36	2026-08-22 16:43:40.095694
28	1	37	2026-08-22 17:02:43.060255
29	1	38	2026-08-22 17:07:34.6391
30	1	39	2026-08-22 17:07:57.734928
31	1	40	2026-08-22 17:18:43.336677
32	1	41	2026-08-22 17:31:51.970346
\.


--
-- Data for Name: students; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.students (id, telegram_id, username, first_name, last_name, role, status, created_at, updated_at, balance, referral_code, last_active_at) FROM stdin;
1	8751649443	xxwhe	Rahimjonov Behro’zbek	\N	ADMIN	ACTIVE	2026-08-22 13:51:05.212814	2026-08-22 17:31:05.06125	50000	E93BD5C3	2026-08-22 17:31:05.059978
2	8509127400	userBEGI	ベギ	\N	ADMIN	ACTIVE	2026-08-22 14:21:03.613059	2026-08-22 15:17:45.891463	0	AC49DA76	2026-08-22 14:21:03.613059
5	1212679182	dilmur0dov1ch	Pov*	\N	STUDENT	ACTIVE	2026-08-22 15:23:50.673655	2026-08-22 15:23:50.673657	0	8A890A23	2026-08-22 15:23:50.673655
7	7225129305	Doctor_Sokina	Сокина	\N	STUDENT	ACTIVE	2026-08-22 15:24:02.354232	2026-08-22 15:24:02.354235	0	EE4A2A62	2026-08-22 15:24:02.354232
3	8168923403	Muoviya_01	محمود	\N	STUDENT	ACTIVE	2026-08-22 15:23:33.068113	2026-08-22 15:24:08.947147	50000	CAFBCBD7	2026-08-22 15:23:33.068113
4	7428386263	Alijonov0	𝐇𝐎𝐉𝐈𝐀𝐊𝐁𝐀𝐑	\N	STUDENT	ACTIVE	2026-08-22 15:23:41.608697	2026-08-22 15:24:22.484905	50000	094FFA6E	2026-08-22 15:23:41.608697
6	7866964911	uzb_samurai	sunnat	\N	STUDENT	ACTIVE	2026-08-22 15:24:01.144649	2026-08-22 15:24:41.491276	50000	B4F67EF0	2026-08-22 15:24:01.144649
9	8903896449	Berlin_0181	_-°-_	Yunus	STUDENT	ACTIVE	2026-08-22 15:25:06.374421	2026-08-22 15:25:18.085514	50000	54E9C384	2026-08-22 15:25:06.374421
11	8704075668	miew_meow	Miew	meow	STUDENT	ACTIVE	2026-08-22 15:26:01.781349	2026-08-22 15:26:01.781351	0	E2A2FDAA	2026-08-22 15:26:01.781349
10	8596313279	Berlin_usv	Ali	\N	STUDENT	ACTIVE	2026-08-22 15:25:49.549788	2026-08-22 15:26:06.301756	50000	B82345CF	2026-08-22 15:25:49.549788
12	8725093961	Berlin_uw	_-_-Yunus	\N	STUDENT	ACTIVE	2026-08-22 15:26:19.870664	2026-08-22 15:26:53.441559	50000	8AFF8363	2026-08-22 15:26:19.870664
13	8662669318	Berlin_6b	Ali	\N	STUDENT	ACTIVE	2026-08-22 15:27:09.530804	2026-08-22 15:27:22.327929	50000	0C7D2DFB	2026-08-22 15:27:09.530804
14	8660880336	Dilimo05	🌙	\N	STUDENT	ACTIVE	2026-08-22 15:27:40.345185	2026-08-22 15:28:13.90651	50000	3EBBFA4E	2026-08-22 15:27:40.345185
15	8271173327	ruslanmarufov	руслан	\N	STUDENT	ACTIVE	2026-08-22 15:28:30.846801	2026-08-22 15:28:30.846804	0	B0ADF557	2026-08-22 15:28:30.846801
8	5758741240	\N	₿	\N	STUDENT	ACTIVE	2026-08-22 15:24:43.932974	2026-08-22 15:28:42.532477	50000	DC8FD9BA	2026-08-22 15:24:43.932974
16	1146828715	Ikrombekov_Sarvar	Сарвар Икромбеков	\N	STUDENT	ACTIVE	2026-08-22 15:29:15.866649	2026-08-22 15:29:15.866651	0	2E59BAFD	2026-08-22 15:29:15.866649
17	6287238461	\N	𝓐𝓫𝓻𝓸𝓻𝓳𝓸𝓷	\N	STUDENT	ACTIVE	2026-08-22 15:29:38.61778	2026-08-22 15:29:38.617782	0	9686AE80	2026-08-22 15:29:38.61778
19	255807661	Akobirs1	Akobir	Sodikov	STUDENT	ACTIVE	2026-08-22 15:30:33.185428	2026-08-22 15:30:33.18543	0	5B91413B	2026-08-22 15:30:33.185428
18	7928292068	xxczvzz	🧢	\N	STUDENT	ACTIVE	2026-08-22 15:30:26.895014	2026-08-22 15:31:15.259439	50000	FF733F92	2026-08-22 15:30:26.895014
20	8088580526	\N	Blue	\N	STUDENT	ACTIVE	2026-08-22 15:31:43.419121	2026-08-22 15:31:43.419123	0	BDE2F75E	2026-08-22 15:31:43.419121
22	1272885318	\N	️	\N	STUDENT	ACTIVE	2026-08-22 15:33:26.068789	2026-08-22 15:33:26.068793	0	63162FBC	2026-08-22 15:33:26.068789
21	2056971474	asadbek_PP	Asadbek	\N	STUDENT	ACTIVE	2026-08-22 15:33:05.554641	2026-08-22 15:33:43.130183	50000	EBAD70C4	2026-08-22 15:33:05.554641
25	6543334581	Umarbek_Samandarov	𝖀𝖒𝖆𝖗𝖇𝖊𝖐	𝕾𝖆𝖒𝖆𝖓𝖉𝖆𝖗𝖔𝖛	STUDENT	ACTIVE	2026-08-22 15:48:17.204568	2026-08-22 15:48:32.659746	50000	C1780B7F	2026-08-22 15:48:17.204568
23	5893512457	super_sukut	Bexruz	\N	STUDENT	ACTIVE	2026-08-22 15:46:45.621285	2026-08-22 15:49:29.464135	50000	DD97B8E5	2026-08-22 15:46:45.621285
26	1017555243	QYB444	︎︎︎︎ ︎︎︎︎	\N	STUDENT	ACTIVE	2026-08-22 15:48:56.696484	2026-08-22 15:49:30.688049	50000	762AB8E3	2026-08-22 15:48:56.696484
24	5799818558	eshtemir0v	Ogʻabek	\N	STUDENT	ACTIVE	2026-08-22 15:47:07.269747	2026-08-22 15:50:24.27044	50000	A325864D	2026-08-22 15:47:07.269747
27	7267911186	ibragimov_0724	Abbos	Ibragimov	STUDENT	ACTIVE	2026-08-22 15:50:14.14903	2026-08-22 15:51:06.160501	50000	D031359D	2026-08-22 15:50:14.14903
28	7759848705	theaaauz	Abdulaziz て	\N	STUDENT	ACTIVE	2026-08-22 15:51:34.921699	2026-08-22 15:51:34.921701	0	F2F758AD	2026-08-22 15:51:34.921699
29	7318949211	adhamikromov	Adham Ikromov	\N	STUDENT	ACTIVE	2026-08-22 15:54:22.350466	2026-08-22 15:54:22.350468	0	FD04B2A6	2026-08-22 15:54:22.350466
30	7726462265	\N	: /𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫𒐫	\N	STUDENT	ACTIVE	2026-08-22 15:59:55.518222	2026-08-22 15:59:55.518224	0	4AC0BEB4	2026-08-22 15:59:55.518222
31	8590841695	yoqubov_w	yoqubov.w	\N	STUDENT	ACTIVE	2026-08-22 16:15:51.875098	2026-08-22 16:16:05.909924	50000	D6DFE2ED	2026-08-22 16:15:51.875098
32	639603792	da11err	Далер	\N	STUDENT	ACTIVE	2026-08-22 16:17:34.788544	2026-08-22 16:17:34.788545	0	F4C21790	2026-08-22 16:17:34.788544
33	5916919618	\N	Abdulaziz	\N	STUDENT	ACTIVE	2026-08-22 16:34:38.160687	2026-08-22 16:34:38.16069	0	9F51B205	2026-08-22 16:34:38.160687
34	6678841861	europianAI	SMN	\N	STUDENT	ACTIVE	2026-08-22 16:37:43.223205	2026-08-22 16:37:43.223207	0	A73D9199	2026-08-22 16:37:43.223205
36	8030342668	nazarov_xusniddin	nazarov	\N	STUDENT	ACTIVE	2026-08-22 16:43:40.090889	2026-08-22 16:43:40.09089	0	23BE96B0	2026-08-22 16:43:40.090889
35	6942301152	\N	M	\N	STUDENT	ACTIVE	2026-08-22 16:43:32.127866	2026-08-22 16:45:57.925052	50000	EDC3CA49	2026-08-22 16:43:32.127866
37	7359675174	Abdulhamidov_zz	🌍Żıŷøɗüłł0ĥ	Abdulhamidov🌍	STUDENT	ACTIVE	2026-08-22 17:02:43.04444	2026-08-22 17:02:43.044443	0	4C07CD18	2026-08-22 17:02:43.04444
39	7495185902	\N	.........	\N	STUDENT	ACTIVE	2026-08-22 17:07:57.721407	2026-08-22 17:07:57.72141	0	4E0096E5	2026-08-22 17:07:57.721411
38	7643248533	bek_zodbek	Bekzod Qudratov	\N	STUDENT	ACTIVE	2026-08-22 17:07:34.62971	2026-08-22 17:13:09.671025	50000	87546494	2026-08-22 17:13:09.670864
40	8883410579	\N	A	\N	STUDENT	ACTIVE	2026-08-22 17:18:43.331646	2026-08-22 17:18:43.331648	0	22595A16	2026-08-22 17:18:43.331649
41	6445400463	Sardorbek_Gulmirzayev	Sardor_Gulmirzayev	Sardorbek_Gulmirzayev	STUDENT	ACTIVE	2026-08-22 17:31:51.960914	2026-08-22 17:31:51.960916	0	D98E55FD	2026-08-22 17:31:51.960917
\.


--
-- Data for Name: system_settings; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.system_settings (key, value) FROM stdin;
\.


--
-- Name: admin_audit_logs_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.admin_audit_logs_id_seq', 3, true);


--
-- Name: balance_transactions_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.balance_transactions_id_seq', 20, true);


--
-- Name: content_blocks_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.content_blocks_id_seq', 1, false);


--
-- Name: content_references_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.content_references_id_seq', 1, false);


--
-- Name: course_purchases_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.course_purchases_id_seq', 1, false);


--
-- Name: courses_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.courses_id_seq', 2, true);


--
-- Name: enrollments_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.enrollments_id_seq', 1, false);


--
-- Name: learning_progress_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.learning_progress_id_seq', 1, false);


--
-- Name: lessons_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.lessons_id_seq', 1, false);


--
-- Name: payment_requests_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.payment_requests_id_seq', 2, true);


--
-- Name: promo_code_usages_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.promo_code_usages_id_seq', 20, true);


--
-- Name: promo_codes_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.promo_codes_id_seq', 1, true);


--
-- Name: referrals_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.referrals_id_seq', 32, true);


--
-- Name: students_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.students_id_seq', 41, true);


--
-- Name: admin_audit_logs admin_audit_logs_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.admin_audit_logs
    ADD CONSTRAINT admin_audit_logs_pkey PRIMARY KEY (id);


--
-- Name: alembic_version alembic_version_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.alembic_version
    ADD CONSTRAINT alembic_version_pkey PRIMARY KEY (version_num);


--
-- Name: balance_transactions balance_transactions_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.balance_transactions
    ADD CONSTRAINT balance_transactions_pkey PRIMARY KEY (id);


--
-- Name: content_blocks content_blocks_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.content_blocks
    ADD CONSTRAINT content_blocks_pkey PRIMARY KEY (id);


--
-- Name: content_references content_references_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.content_references
    ADD CONSTRAINT content_references_pkey PRIMARY KEY (id);


--
-- Name: course_purchases course_purchases_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.course_purchases
    ADD CONSTRAINT course_purchases_pkey PRIMARY KEY (id);


--
-- Name: courses courses_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.courses
    ADD CONSTRAINT courses_pkey PRIMARY KEY (id);


--
-- Name: enrollments enrollments_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.enrollments
    ADD CONSTRAINT enrollments_pkey PRIMARY KEY (id);


--
-- Name: learning_progress learning_progress_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.learning_progress
    ADD CONSTRAINT learning_progress_pkey PRIMARY KEY (id);


--
-- Name: lessons lessons_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.lessons
    ADD CONSTRAINT lessons_pkey PRIMARY KEY (id);


--
-- Name: payment_requests payment_requests_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.payment_requests
    ADD CONSTRAINT payment_requests_pkey PRIMARY KEY (id);


--
-- Name: promo_code_usages promo_code_usages_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.promo_code_usages
    ADD CONSTRAINT promo_code_usages_pkey PRIMARY KEY (id);


--
-- Name: promo_codes promo_codes_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.promo_codes
    ADD CONSTRAINT promo_codes_pkey PRIMARY KEY (id);


--
-- Name: referrals referrals_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.referrals
    ADD CONSTRAINT referrals_pkey PRIMARY KEY (id);


--
-- Name: referrals referrals_referred_id_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.referrals
    ADD CONSTRAINT referrals_referred_id_key UNIQUE (referred_id);


--
-- Name: students students_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.students
    ADD CONSTRAINT students_pkey PRIMARY KEY (id);


--
-- Name: students students_telegram_id_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.students
    ADD CONSTRAINT students_telegram_id_key UNIQUE (telegram_id);


--
-- Name: system_settings system_settings_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.system_settings
    ADD CONSTRAINT system_settings_pkey PRIMARY KEY (key);


--
-- Name: balance_transactions uq_balance_transactions_payment_id; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.balance_transactions
    ADD CONSTRAINT uq_balance_transactions_payment_id UNIQUE (payment_id);


--
-- Name: balance_transactions uq_balance_transactions_purchase_id; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.balance_transactions
    ADD CONSTRAINT uq_balance_transactions_purchase_id UNIQUE (purchase_id);


--
-- Name: lessons uq_course_lesson_order; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.lessons
    ADD CONSTRAINT uq_course_lesson_order UNIQUE (course_id, lesson_order);


--
-- Name: course_purchases uq_course_purchases_student_course; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.course_purchases
    ADD CONSTRAINT uq_course_purchases_student_course UNIQUE (student_id, course_id);


--
-- Name: enrollments uq_student_course_enrollment; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.enrollments
    ADD CONSTRAINT uq_student_course_enrollment UNIQUE (student_id, course_id);


--
-- Name: learning_progress uq_student_lesson_progress; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.learning_progress
    ADD CONSTRAINT uq_student_lesson_progress UNIQUE (student_id, lesson_id);


--
-- Name: promo_code_usages uq_student_promo_code; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.promo_code_usages
    ADD CONSTRAINT uq_student_promo_code UNIQUE (student_id, promo_code_id);


--
-- Name: ix_admin_audit_logs_admin_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_admin_audit_logs_admin_id ON public.admin_audit_logs USING btree (admin_id);


--
-- Name: ix_balance_transactions_student_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_balance_transactions_student_id ON public.balance_transactions USING btree (student_id);


--
-- Name: ix_content_blocks_lesson_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_content_blocks_lesson_id ON public.content_blocks USING btree (lesson_id);


--
-- Name: ix_course_purchases_course_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_course_purchases_course_id ON public.course_purchases USING btree (course_id);


--
-- Name: ix_course_purchases_student_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_course_purchases_student_id ON public.course_purchases USING btree (student_id);


--
-- Name: ix_enrollments_course_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_enrollments_course_id ON public.enrollments USING btree (course_id);


--
-- Name: ix_enrollments_student_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_enrollments_student_id ON public.enrollments USING btree (student_id);


--
-- Name: ix_learning_progress_course_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_learning_progress_course_id ON public.learning_progress USING btree (course_id);


--
-- Name: ix_learning_progress_lesson_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_learning_progress_lesson_id ON public.learning_progress USING btree (lesson_id);


--
-- Name: ix_learning_progress_student_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_learning_progress_student_id ON public.learning_progress USING btree (student_id);


--
-- Name: ix_lessons_content_reference_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_lessons_content_reference_id ON public.lessons USING btree (content_reference_id);


--
-- Name: ix_lessons_course_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_lessons_course_id ON public.lessons USING btree (course_id);


--
-- Name: ix_payment_requests_student_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_payment_requests_student_id ON public.payment_requests USING btree (student_id);


--
-- Name: ix_promo_code_usages_promo_code_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_promo_code_usages_promo_code_id ON public.promo_code_usages USING btree (promo_code_id);


--
-- Name: ix_promo_code_usages_student_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_promo_code_usages_student_id ON public.promo_code_usages USING btree (student_id);


--
-- Name: ix_promo_codes_code; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX ix_promo_codes_code ON public.promo_codes USING btree (code);


--
-- Name: ix_referrals_referrer_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_referrals_referrer_id ON public.referrals USING btree (referrer_id);


--
-- Name: ix_students_referral_code; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX ix_students_referral_code ON public.students USING btree (referral_code);


--
-- Name: ix_students_telegram_id; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX ix_students_telegram_id ON public.students USING btree (telegram_id);


--
-- Name: balance_transactions balance_transactions_student_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.balance_transactions
    ADD CONSTRAINT balance_transactions_student_id_fkey FOREIGN KEY (student_id) REFERENCES public.students(id) ON DELETE CASCADE;


--
-- Name: content_blocks content_blocks_lesson_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.content_blocks
    ADD CONSTRAINT content_blocks_lesson_id_fkey FOREIGN KEY (lesson_id) REFERENCES public.lessons(id) ON DELETE CASCADE;


--
-- Name: course_purchases course_purchases_course_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.course_purchases
    ADD CONSTRAINT course_purchases_course_id_fkey FOREIGN KEY (course_id) REFERENCES public.courses(id) ON DELETE CASCADE;


--
-- Name: course_purchases course_purchases_student_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.course_purchases
    ADD CONSTRAINT course_purchases_student_id_fkey FOREIGN KEY (student_id) REFERENCES public.students(id) ON DELETE CASCADE;


--
-- Name: enrollments enrollments_course_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.enrollments
    ADD CONSTRAINT enrollments_course_id_fkey FOREIGN KEY (course_id) REFERENCES public.courses(id) ON DELETE CASCADE;


--
-- Name: enrollments enrollments_student_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.enrollments
    ADD CONSTRAINT enrollments_student_id_fkey FOREIGN KEY (student_id) REFERENCES public.students(id) ON DELETE CASCADE;


--
-- Name: balance_transactions fk_balance_transactions_payment_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.balance_transactions
    ADD CONSTRAINT fk_balance_transactions_payment_id FOREIGN KEY (payment_id) REFERENCES public.payment_requests(id) ON DELETE SET NULL;


--
-- Name: balance_transactions fk_balance_transactions_purchase_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.balance_transactions
    ADD CONSTRAINT fk_balance_transactions_purchase_id FOREIGN KEY (purchase_id) REFERENCES public.course_purchases(id) ON DELETE SET NULL;


--
-- Name: lessons fk_lessons_content_reference; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.lessons
    ADD CONSTRAINT fk_lessons_content_reference FOREIGN KEY (content_reference_id) REFERENCES public.content_references(id) ON DELETE SET NULL;


--
-- Name: learning_progress learning_progress_course_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.learning_progress
    ADD CONSTRAINT learning_progress_course_id_fkey FOREIGN KEY (course_id) REFERENCES public.courses(id) ON DELETE CASCADE;


--
-- Name: learning_progress learning_progress_lesson_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.learning_progress
    ADD CONSTRAINT learning_progress_lesson_id_fkey FOREIGN KEY (lesson_id) REFERENCES public.lessons(id) ON DELETE CASCADE;


--
-- Name: learning_progress learning_progress_student_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.learning_progress
    ADD CONSTRAINT learning_progress_student_id_fkey FOREIGN KEY (student_id) REFERENCES public.students(id) ON DELETE CASCADE;


--
-- Name: lessons lessons_course_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.lessons
    ADD CONSTRAINT lessons_course_id_fkey FOREIGN KEY (course_id) REFERENCES public.courses(id) ON DELETE CASCADE;


--
-- Name: payment_requests payment_requests_student_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.payment_requests
    ADD CONSTRAINT payment_requests_student_id_fkey FOREIGN KEY (student_id) REFERENCES public.students(id) ON DELETE CASCADE;


--
-- Name: promo_code_usages promo_code_usages_promo_code_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.promo_code_usages
    ADD CONSTRAINT promo_code_usages_promo_code_id_fkey FOREIGN KEY (promo_code_id) REFERENCES public.promo_codes(id) ON DELETE CASCADE;


--
-- Name: promo_code_usages promo_code_usages_student_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.promo_code_usages
    ADD CONSTRAINT promo_code_usages_student_id_fkey FOREIGN KEY (student_id) REFERENCES public.students(id) ON DELETE CASCADE;


--
-- Name: referrals referrals_referred_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.referrals
    ADD CONSTRAINT referrals_referred_id_fkey FOREIGN KEY (referred_id) REFERENCES public.students(id) ON DELETE CASCADE;


--
-- Name: referrals referrals_referrer_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.referrals
    ADD CONSTRAINT referrals_referrer_id_fkey FOREIGN KEY (referrer_id) REFERENCES public.students(id) ON DELETE CASCADE;


--
-- PostgreSQL database dump complete
--

\unrestrict iTQDPkhaWatxUgUDniBqvYS9eYRp8Tpmvxum9ThMSu64bd87AZ2bxd9d821D8sN

