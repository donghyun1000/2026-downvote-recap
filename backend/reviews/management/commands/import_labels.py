"""분류 결과를 DB에 넣기. 사람, 단어, LLM 모두 같은 모양의 표를 쓴다

실행: python manage.py import_labels ../data/keyword_labels.csv --kind keyword --name 단어-v2
      python manage.py import_labels ../data/gold_200.xlsx --kind human --name 정답-200

표의 열: review_id, 속성 이름들(불만이 있으면 1), 불만 없음(선택), 애매함(선택)
'불만 없음' 열이 있으면 아무 표시도 없는 줄은 '아직 안 봄'으로 보고 멈춘다. --skip-empty를 붙이면 건너뛴다.
"""
import csv
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from reviews.models import Attribute, Label, LabelRun, Review

NONE, UNSURE = '불만 없음', '애매함'


def read(path):
    """[(줄 번호, {열 이름: 값})] 목록. CSV와 엑셀을 읽는다"""
    if Path(path).suffix.lower() == '.xlsx':
        from openpyxl import load_workbook
        book = load_workbook(path, read_only=True, data_only=True)
        rows = [list(r) for r in book.active.iter_rows(values_only=True)]
        book.close()  # read_only로 열면 닫을 때까지 파일을 잡고 있다
    else:
        with open(path, encoding='utf-8-sig', newline='') as f:
            rows = list(csv.reader(f))
    if not rows:
        raise CommandError('빈 파일입니다.')
    header = [str(h or '').strip() for h in rows[0]]
    return header, [(i, dict(zip(header, r))) for i, r in enumerate(rows[1:], 2) if any(v not in (None, '') for v in r)]


def checked(value):
    """표시한 칸이면 True, 빈칸이나 0이면 False"""
    text = str('' if value is None else value).strip()
    if text in ('1', '1.0'):
        return True
    if text in ('', '0', '0.0'):
        return False
    raise ValueError(f"1이나 빈칸이어야 하는데 '{text}'입니다")


class Command(BaseCommand):
    help = '분류 결과를 DB에 넣는다'

    def add_arguments(self, parser):
        parser.add_argument('path')
        parser.add_argument('--kind', required=True, choices=LabelRun.Kind.values)
        parser.add_argument('--name', required=True)
        parser.add_argument('--model', default='')
        parser.add_argument('--prompt-version', default='')
        parser.add_argument('--note', default='')
        parser.add_argument('--replace', action='store_true', help='같은 이름의 결과를 지우고 새로 넣는다')
        parser.add_argument('--skip-empty', action='store_true', help='아직 안 적은 줄은 건너뛴다')

    def handle(self, path, kind, name, replace, skip_empty, **options):
        header, rows = read(path)
        attributes = [a for a in Attribute.objects.all() if a.name in header]
        if 'review_id' not in header or not attributes:
            raise CommandError("'review_id' 열과 속성 이름 열이 필요합니다. 속성이 없으면 먼저 loaddata base 를 실행하세요.")

        found, empty, errors = {}, [], []
        for line, row in rows:
            try:
                review_id = int(str(row['review_id']).strip())
                chosen = [a for a in attributes if checked(row[a.name])]
                none, unsure = checked(row.get(NONE)), checked(row.get(UNSURE))
                if review_id in found:
                    raise ValueError(f'review_id {review_id}이(가) 두 번 나옵니다')
                if none and chosen:
                    raise ValueError(f"'{NONE}'과 불만이 같이 표시돼 있습니다")
            except (ValueError, TypeError) as e:
                errors.append(f'{line}행: {e}')
                continue
            if NONE in header and not (chosen or none or unsure):
                empty.append(line)
            else:
                found[review_id] = chosen, unsure
        known = set(Review.objects.filter(pk__in=found).values_list('pk', flat=True))
        errors += [f'review_id {i}: DB에 없는 리뷰입니다' for i in found if i not in known]
        if errors:
            raise CommandError('저장하지 않았습니다.\n' + '\n'.join(errors[:20]) + (f'\n… 모두 {len(errors)}개' if len(errors) > 20 else ''))
        if empty and not skip_empty:
            raise CommandError(f'아직 안 적은 줄이 {len(empty)}개 있어 저장하지 않았습니다 (처음 줄: {empty[0]}행). '
                               '적은 것만 넣으려면 --skip-empty를 붙이세요.')
        if not found:
            raise CommandError('저장할 줄이 없습니다.')

        with transaction.atomic():
            old = LabelRun.objects.filter(name=name)
            if old.exists() and not replace:
                raise CommandError(f"'{name}' 결과가 이미 있습니다. 바꾸려면 --replace를 붙이세요.")
            old.delete()
            run = LabelRun.objects.create(name=name, kind=kind, model=options['model'],
                                          prompt_version=options['prompt_version'], note=options['note'])
            run.attributes.set(attributes)
            Label.objects.bulk_create([Label(run=run, review_id=i, unsure=u) for i, (_, u) in found.items()], batch_size=500)
            pk = dict(run.labels.values_list('review_id', 'pk'))
            link = Label.attributes.through
            link.objects.bulk_create([link(label_id=pk[i], attribute_id=a.pk) for i, (chosen, _) in found.items() for a in chosen],
                                     batch_size=500)
        self.stdout.write(f"'{name}' 저장: 리뷰 {len(found):,}건, 속성 {len(attributes)}개, "
                          f'애매함 {sum(u for _, u in found.values())}건, 건너뜀 {len(empty)}건')
