"""Show the source of the later strength credited to the weak April 6 line."""
import sys
from prepare_review import OUT, ROOT, T, RAW, sha, write


def main():
    sys.path.insert(0, str(T / 'unlabelled_origin_review_20261016'))
    import render_bars as plot
    from PIL import Image, ImageDraw
    lines = [(85211.738329556, 'Ваша граница канала'),
             (83774.3, 'Робот: High 6 апреля')]
    panels = [
        ('2025-02-25', '2025-04-25', lines,
         [('2025-04-06', 'H', '6 апреля')], 'Исходная слабая опора: ответ автора уже сохранён'),
        ('2025-11-20', '2025-12-31', lines,
         [('2025-12-01', 'L', '1 декабря')], 'Позднее движение, повышающее балл робота'),
        ('2025-11-26', '2025-12-05', lines,
         [('2025-12-01', 'L', '1 декабря'), ('2025-12-03', 'H', '3 декабря')],
         'К какой линии относится подтверждение 1 декабря?'),
        ('2025-04-15', '2025-04-25', lines,
         [('2025-04-20', 'L', '20 апреля')], 'Другое позднее подтверждение той же апрельской цены'),
    ]
    image = Image.new('RGB', (2400, 1540), 'white')
    draw = ImageDraw.Draw(image)
    boxes = [(25,100,1188,755), (1212,100,2375,755),
             (25,780,1188,1435), (1212,780,2375,1435)]
    metadata = [plot.panel(draw, box, *spec) for box, spec in zip(boxes, panels)]
    draw.text((35,25), 'BTC: слабая линия 83 774,3 и поздний бар 1 декабря 2025',
              font=plot.font(31), fill='#172c44')
    draw.text((35,1460), 'D1, UTC. Вертикаль — High–Low; слева — Open, справа — Close. '
              'Сравнивается принадлежность позднего подтверждения.', font=plot.font(22), fill='#526173')
    draw.text((35,1495), 'Окончательный авторский отказ от рабочего уровня 6 апреля не пересматривается.',
              font=plot.font(21), fill='#526173')
    chart = OUT / 'charts/BTC_Apr6_Dec1_late_confirmation.png'
    image.save(chart)
    write('charts/BTC_Apr6_Dec1_late_confirmation.json', {
        'raw_source': RAW.relative_to(ROOT).as_posix(), 'raw_sha256': sha(RAW),
        'panels': metadata, 'synthetic_data': False, 'chart_sha256': sha(chart),
        'future_confirmations_displayed_retrospectively': True,
        'Apr6_author_working_rejection_already_settled': True,
    })
    print({'late_confirmation_chart_created': True})


if __name__ == '__main__':
    main()
