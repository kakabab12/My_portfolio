-- 제약조건 없이 쌓인 자료를 고친 다음 제약조건을 건다 (MySQL 8)
-- 표본 자료는 이 저장소에 올리면서 새로 만든 것이다.
CREATE DATABASE IF NOT EXISTS shop_practice;
USE shop_practice;
DROP TABLE IF EXISTS order_item, orders, product, customer;

CREATE TABLE customer   (cust_id INT, name VARCHAR(50), email VARCHAR(100));
CREATE TABLE product    (product_id INT, name VARCHAR(100), sku VARCHAR(50), price DECIMAL(10,2));
CREATE TABLE orders     (order_id INT, cust_id INT, order_date DATE, total_amount DECIMAL(10,2));
CREATE TABLE order_item (order_item_id INT, order_id INT, product_id INT, quantity INT, unit_price DECIMAL(10,2));

INSERT INTO customer VALUES
  (1, '가람', 'garam@example.com'), (1, '가람', 'garam.old@example.com'),   -- 번호가 겹친다
  (2, '나래', 'narae@example.com'), (3, NULL, 'user3@example.com');         -- 이름이 없다
INSERT INTO product VALUES
  (10, '드라이버', 'T-01', 8000), (11, '니퍼', 'T-02', -1),                 -- 값이 음수다
  (12, '줄자', 'T-03', 0), (13, '드라이버', 'T-01', 7500);                  -- 재고 코드가 겹친다
INSERT INTO orders VALUES
  (100, 1, '2025-03-02', 16000), (101, 2, '2025-03-03', -500), (102, 77, '2025-03-04', 8000);   -- 77번 손님은 없다
INSERT INTO order_item VALUES
  (1, 100, 10, 2, 8000), (2, 100, 11, 0, 5000), (3, 900, 10, 1, 8000), (4, 101, 55, 1, 3000);   -- 900번 주문, 55번 상품은 없다

-- 1) 고치기. 하나라도 잘못되면 되돌릴 수 있게 묶는다
START TRANSACTION;
DELETE FROM customer WHERE cust_id = 1 AND email = 'garam.old@example.com';
UPDATE customer SET name = '미등록고객' WHERE name IS NULL;
DELETE FROM product WHERE product_id = 13;
UPDATE product SET price = 10000 WHERE price <= 0;
UPDATE orders SET total_amount = 0 WHERE total_amount < 0;
UPDATE order_item SET quantity = 1 WHERE quantity <= 0;
-- 부모가 없는 자식 행은 위에서 아래 순서로 지운다 (주문을 먼저 지워야 그 주문의 상품도 걸러진다)
DELETE FROM orders     WHERE cust_id    NOT IN (SELECT cust_id    FROM customer);
DELETE FROM order_item WHERE order_id   NOT IN (SELECT order_id   FROM orders);
DELETE FROM order_item WHERE product_id NOT IN (SELECT product_id FROM product);
COMMIT;

-- 2) 다시는 들어오지 못하게 막기
ALTER TABLE customer
  ADD PRIMARY KEY (cust_id), MODIFY COLUMN name VARCHAR(50) NOT NULL, ADD UNIQUE (email);
ALTER TABLE product
  ADD PRIMARY KEY (product_id), ADD UNIQUE (sku), ADD CHECK (price > 0);
ALTER TABLE orders
  ADD PRIMARY KEY (order_id), ADD CHECK (total_amount >= 0),
  ADD FOREIGN KEY (cust_id) REFERENCES customer (cust_id);
ALTER TABLE order_item
  ADD PRIMARY KEY (order_item_id), ADD CHECK (quantity > 0),
  ADD FOREIGN KEY (order_id) REFERENCES orders (order_id),
  ADD FOREIGN KEY (product_id) REFERENCES product (product_id);
