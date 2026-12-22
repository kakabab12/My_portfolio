-- 상품 리뷰: 등급 함수, 등록 프로시저, 고치기 전 내용을 남기는 수정 프로시저 (MySQL 8)
CREATE DATABASE IF NOT EXISTS review_practice;
USE review_practice;
DROP TABLE IF EXISTS review_history, review, product, user_account;

CREATE TABLE user_account (user_id INT AUTO_INCREMENT PRIMARY KEY, name VARCHAR(50) NOT NULL);
CREATE TABLE product      (product_id INT AUTO_INCREMENT PRIMARY KEY, name VARCHAR(100) NOT NULL);
CREATE TABLE review (
  review_id INT AUTO_INCREMENT PRIMARY KEY, user_id INT NOT NULL, product_id INT NOT NULL,
  score INT NOT NULL, comment VARCHAR(500), created_at DATE NOT NULL,
  FOREIGN KEY (user_id) REFERENCES user_account (user_id),
  FOREIGN KEY (product_id) REFERENCES product (product_id));
CREATE TABLE review_history (
  hist_id INT AUTO_INCREMENT PRIMARY KEY, review_id INT NOT NULL,
  old_score INT NOT NULL, old_comment VARCHAR(500), changed_at DATETIME NOT NULL,
  FOREIGN KEY (review_id) REFERENCES review (review_id));

DELIMITER $$

DROP FUNCTION IF EXISTS fn_review_grade $$
CREATE FUNCTION fn_review_grade(p_score INT) RETURNS CHAR(1) DETERMINISTIC
BEGIN
  RETURN CASE WHEN p_score >= 90 THEN 'A' WHEN p_score >= 80 THEN 'B'
              WHEN p_score >= 70 THEN 'C' WHEN p_score >= 60 THEN 'D' ELSE 'F' END;
END $$

DROP PROCEDURE IF EXISTS sp_add_review $$
CREATE PROCEDURE sp_add_review(IN p_user_id INT, IN p_product_id INT, IN p_score INT, IN p_comment VARCHAR(500))
proc: BEGIN
  DECLARE v_count INT DEFAULT 0;

  SELECT COUNT(*) INTO v_count FROM user_account WHERE user_id = p_user_id;
  IF v_count = 0 THEN SELECT '실패: 존재하지 않는 사용자입니다.' AS msg; LEAVE proc; END IF;

  SELECT COUNT(*) INTO v_count FROM product WHERE product_id = p_product_id;
  IF v_count = 0 THEN SELECT '실패: 존재하지 않는 상품입니다.' AS msg; LEAVE proc; END IF;

  IF p_score < 0 OR p_score > 100 THEN SELECT '실패: 점수는 0~100 사이여야 합니다.' AS msg; LEAVE proc; END IF;

  SELECT COUNT(*) INTO v_count FROM review WHERE user_id = p_user_id AND product_id = p_product_id;
  IF v_count > 0 THEN SELECT '실패: 이미 이 상품에 리뷰를 작성했습니다.' AS msg; LEAVE proc; END IF;

  INSERT INTO review (user_id, product_id, score, comment, created_at)
  VALUES (p_user_id, p_product_id, p_score, p_comment, CURDATE());
  SELECT '성공: 리뷰가 등록되었습니다.' AS msg;
END proc $$

DROP PROCEDURE IF EXISTS sp_update_review $$
CREATE PROCEDURE sp_update_review(IN p_review_id INT, IN p_score INT, IN p_comment VARCHAR(500))
proc: BEGIN
  DECLARE v_old_score INT;
  DECLARE v_old_comment VARCHAR(500);

  SELECT score, comment INTO v_old_score, v_old_comment FROM review WHERE review_id = p_review_id;
  IF v_old_score IS NULL THEN SELECT '실패: 존재하지 않는 리뷰입니다.' AS msg; LEAVE proc; END IF;
  IF p_score < 0 OR p_score > 100 THEN SELECT '실패: 점수는 0~100 사이여야 합니다.' AS msg; LEAVE proc; END IF;

  -- 고치기 전 값을 먼저 이력에 남긴다
  INSERT INTO review_history (review_id, old_score, old_comment, changed_at)
  VALUES (p_review_id, v_old_score, v_old_comment, NOW());
  UPDATE review SET score = p_score, comment = p_comment WHERE review_id = p_review_id;
  SELECT '성공: 리뷰가 수정되었습니다.' AS msg;
END proc $$

DELIMITER ;
