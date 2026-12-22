"""CIFAR-10 사진 10종을 나누는 합성곱 신경망 (과제 제출본에서 직접 짠 모델과 학습 부분).

준비: pip install tensorflow matplotlib     실행: python cifar10_cnn.py   (GPU 권장)
"""
import tensorflow as tf
from tensorflow.keras import layers, regularizers

EPOCHS, BATCH = 40, 512


def block(filters, drop):
    """합성곱 두 번(정규화, swish) 다음에 풀링과 드롭아웃."""
    out = []
    for _ in range(2):
        out += [layers.Conv2D(filters, 3, padding="same", kernel_initializer="he_normal"),
                layers.BatchNormalization(), layers.Activation("swish")]
    return out + [layers.MaxPool2D(2), layers.Dropout(drop)]


def build():
    return tf.keras.Sequential([
        layers.Input((32, 32, 3)),
        layers.RandomFlip("horizontal"), layers.RandomTranslation(0.1, 0.1),        # 데이터 늘리기. 학습할 때만 켜진다
        *block(128, 0.2), *block(256, 0.3), *block(512, 0.4),
        layers.Flatten(),
        layers.Dense(1024, kernel_initializer="he_normal", kernel_regularizer=regularizers.l2(1e-5)),
        layers.BatchNormalization(), layers.Activation("swish"), layers.Dropout(0.2),
        layers.Dense(10, activation="softmax")])


def main():
    tf.keras.utils.set_random_seed(42)
    (x, y), (xt, yt) = tf.keras.datasets.cifar10.load_data()
    x, xt = x.astype("float32") / 255, xt.astype("float32") / 255
    y, yt = tf.keras.utils.to_categorical(y, 10), tf.keras.utils.to_categorical(yt, 10)

    model = build()
    lr = tf.keras.optimizers.schedules.CosineDecay(0.002, EPOCHS * (len(x) // BATCH), alpha=0.01)
    model.compile(tf.keras.optimizers.Nadam(lr, clipnorm=1.0),
                  tf.keras.losses.CategoricalCrossentropy(label_smoothing=0.1), ["accuracy"])
    model.fit(x, y, epochs=EPOCHS, batch_size=BATCH, validation_split=0.2, verbose=2)
    print("시험 정확도 %.4f" % model.evaluate(xt, yt, verbose=0)[1])


if __name__ == "__main__":
    main()
