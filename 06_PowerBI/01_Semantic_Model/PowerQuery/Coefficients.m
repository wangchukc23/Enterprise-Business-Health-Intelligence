let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_coefficients.csv"), [Delimiter=",", Columns=11, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Feature", type text}, {"StandardizedCoefficient", type number}, {"OddsRatioPerScalerUnit", type number}, {"RawUnitCoefficient", type number}, {"OddsRatioPerRawUnit", type number}, {"TrainingImputationMedian", type number}, {"TrainingMean", type number}, {"TrainingScale", type number}, {"TrainingVariance", type number}, {"Direction", type text}, {"Interpretation", type text}}, "en-US")
in
    Typed
